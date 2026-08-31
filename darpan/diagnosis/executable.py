"""
Symbolic diagnosis: run the candidate bugs and see which one the student ran.

Because every misconception in the library is *executable*, we do not have to
guess which one a student applied — we can apply all the plausible ones to their
actual problem and check which reproduces their answer and their working.

This is the honest baseline. Any neural model we train later has to beat it, and
on a large slice of the library it cannot, because this is exact.

Empirical structure of the library (see scripts/build_operation_map.py):
  - 102 malrules span 58 distinct problem operations
  - 45 malrules are the ONLY bug for their operation -> symbolically unambiguous
  - 57 sit in confusion sets of 2-5 -> need step-trace disambiguation

So the real task is never "1 of 102". It is "1 of 1" or "1 of a handful", which
is a far more tractable problem than retrieval over the whole space.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from engine import registry

OPERATION_MAP_PATH = Path(__file__).parent.parent / "data" / "operation_map.json"


@dataclass
class Candidate:
    """One misconception that could explain the student's work."""

    malrule_id: str
    name: str
    description: str
    predicted_answer: str
    predicted_steps: list[str]
    answer_match: bool
    step_similarity: float  # 0..1, only meaningful when student steps were given
    divergence_index: Optional[int]

    @property
    def score(self) -> float:
        """
        Answer match dominates: reproducing the student's exact wrong answer is
        strong evidence, and step similarity only breaks ties between bugs that
        all reproduce it.
        """
        return (1.0 if self.answer_match else 0.0) + self.step_similarity

    def to_dict(self) -> dict:
        return {
            "malrule_id": self.malrule_id,
            "name": self.name,
            "description": self.description,
            "predicted_answer": self.predicted_answer,
            "answer_match": self.answer_match,
            "step_similarity": round(self.step_similarity, 4),
            "score": round(self.score, 4),
            "divergence_index": self.divergence_index,
        }


def _normalise(step: Any) -> str:
    return " ".join(str(step).split()).lower()


@lru_cache(maxsize=1)
def operation_index() -> dict[str, list[str]]:
    """
    operation -> malrule ids that generate problems of that operation.

    Cached on disk because building it instantiates every generator in the
    library, which is slow enough to matter during development.
    """
    if OPERATION_MAP_PATH.exists():
        data = json.loads(OPERATION_MAP_PATH.read_text())
        return {k: v for k, v in data.items() if not k.startswith("ERR:")}

    index: dict[str, list[str]] = {}
    for spec in registry.specs():
        try:
            generator, _, _ = registry.instantiate(spec.id)
            operation = getattr(generator.generate(seed=99), "operation", "?")
        except Exception:
            continue
        index.setdefault(operation, []).append(spec.id)

    OPERATION_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
    OPERATION_MAP_PATH.write_text(json.dumps(index, indent=1))
    return index


def candidates_for_operation(operation: str) -> list[str]:
    """The confusion set for this problem type."""
    return list(operation_index().get(operation, []))


def step_similarity(student_steps: list[str], predicted_steps: list[str]) -> float:
    """
    How closely the student's working matches what this bug would produce.

    Uses sequence alignment over normalised step strings rather than set overlap,
    because *order* is exactly what distinguishes procedural bugs from one
    another — two malrules can touch the same intermediate values in different
    sequences.
    """
    if not student_steps or not predicted_steps:
        return 0.0
    a = [_normalise(s) for s in student_steps if _normalise(s)]
    b = [_normalise(s) for s in predicted_steps if _normalise(s)]
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def diagnose(
    problem: Any,
    student_answer: str,
    student_steps: Optional[list[str]] = None,
    restrict_to: Optional[list[str]] = None,
) -> list[Candidate]:
    """
    Rank misconceptions that could have produced this student's work.

    Args:
        problem: the MalruleLib Problem the student was actually given
        student_answer: what they wrote as the final answer
        student_steps: their working, if captured (this is what the step editor is for)
        restrict_to: override the candidate set; defaults to the operation's confusion set

    Returns:
        Candidates ordered best-first. Empty means no known bug explains this,
        which is itself useful information — it usually means a slip rather than
        a misconception, and the product should say so rather than invent a bug.
    """
    operation = getattr(problem, "operation", "")
    pool = restrict_to if restrict_to is not None else candidates_for_operation(operation)

    target = str(student_answer).strip()
    results: list[Candidate] = []

    for malrule_id in pool:
        try:
            spec = registry.get(malrule_id)
            _, malrule, _ = registry.instantiate(malrule_id)
            solution = malrule.solve(problem)
        except Exception:
            continue  # this bug does not apply to this problem shape

        predicted_steps = [_normalise(s) for s in solution.steps]
        predicted_answer = str(solution.answer).strip()

        results.append(
            Candidate(
                malrule_id=malrule_id,
                name=spec.name,
                description=spec.description,
                predicted_answer=predicted_answer,
                predicted_steps=[str(s) for s in solution.steps],
                answer_match=_answers_equal(predicted_answer, target),
                step_similarity=step_similarity(student_steps or [], predicted_steps),
                divergence_index=None,
            )
        )

    results.sort(key=lambda c: c.score, reverse=True)
    return results


def _answers_equal(a: str, b: str) -> bool:
    """
    Compare answers tolerantly. Students write 2/1 and 2 and 2.0 for the same
    thing, and treating those as different diagnoses would be wrong.
    """
    a, b = a.strip(), b.strip()
    if a == b:
        return True
    for x, y in ((a, b), (b, a)):
        try:
            if abs(float(x) - float(y)) < 1e-9:
                return True
        except ValueError:
            pass
    try:
        from fractions import Fraction

        return Fraction(a.replace(" ", "")) == Fraction(b.replace(" ", ""))
    except Exception:
        return False


def diagnose_from_provenance(
    malrule_id: str,
    seed: int,
    student_answer: str,
    student_steps: Optional[list[str]] = None,
    level: int = 5,
) -> list[Candidate]:
    """
    Diagnose when we know how the problem was generated.

    This is the production path: DARPAN serves problems it generated itself, so
    the Problem object is always reconstructible from (malrule_id, seed).
    """
    generator, _, _ = registry.instantiate(malrule_id, level=level)
    problem = generator.generate(seed=seed)
    return diagnose(problem, student_answer, student_steps)
