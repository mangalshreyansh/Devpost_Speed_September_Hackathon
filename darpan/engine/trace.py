"""
Paired step traces: the correct procedure and the buggy one, side by side.

The divergence index — the first step where the two paths part company — is the
single most important field DARPAN produces. It is what the student has to
locate, what the interface highlights, and what the diagnosis model is trained
to recover from a piece of student work.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Any, Optional

from . import registry


@dataclass
class Trace:
    """One problem, worked two ways."""

    malrule_id: str
    malrule_name: str
    category: str
    problem_text: str
    operation: str
    operands: list[Any]
    correct_steps: list[str]
    malrule_steps: list[str]
    correct_answer: str
    malrule_answer: str
    answers_differ: bool
    divergence_index: Optional[int]
    seed: int
    template: Optional[str] = None
    correct_steps_verbose: list[str] = None
    malrule_steps_verbose: list[str] = None

    def __post_init__(self) -> None:
        if self.correct_steps_verbose is None:
            self.correct_steps_verbose = []
        if self.malrule_steps_verbose is None:
            self.malrule_steps_verbose = []

    @property
    def problem_hash(self) -> str:
        payload = f"{self.malrule_id}:{self.problem_text}:{self.seed}"
        return hashlib.md5(payload.encode()).hexdigest()[:8]

    @property
    def is_usable(self) -> bool:
        """
        A trace only teaches something if the bug actually changes the outcome
        and the paths visibly separate. Some seeds produce coincidental
        agreement (a malrule that happens to be right for these numbers), and
        those must never reach a student.
        """
        return self.answers_differ and self.divergence_index is not None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["problem_hash"] = self.problem_hash
        return data


def _normalise(step: Any) -> str:
    return " ".join(str(step).split())


_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def answers_equivalent(a: str, b: str) -> bool:
    """
    Do two answer strings denote the same value?

    String inequality is not good enough, and getting this wrong is expensive.
    A malrule that produces "2.0 x 10^3" against a correct "2 x 10^3" is not a
    misconception anyone can see: it is the same number typeset differently.
    Treating that as a divergence hands a student working that is actually
    correct and asks them to find the error in it, which teaches nothing and
    costs the diagnosis its credibility.

    So: compare the whole string numerically where that is possible, and
    otherwise compare structurally, by checking the non-numeric skeleton
    matches and every numeric token is equal in value rather than in spelling.
    """
    a, b = _normalise(a), _normalise(b)
    if a == b:
        return True

    for x, y in ((a, b), (b, a)):
        try:
            if Fraction(x.replace(" ", "")) == Fraction(y.replace(" ", "")):
                return True
        except (ValueError, ZeroDivisionError):
            pass

    # Structural comparison: "2 x 10^3" vs "2.0 x 10^3" share the skeleton
    # "# x #^#" and the token values 2, 10, 3.
    skeleton_a = _NUM.sub("#", a).lower()
    skeleton_b = _NUM.sub("#", b).lower()
    if skeleton_a != skeleton_b:
        return False

    tokens_a = _NUM.findall(a)
    tokens_b = _NUM.findall(b)
    if len(tokens_a) != len(tokens_b):
        return False

    for x, y in zip(tokens_a, tokens_b):
        try:
            if Fraction(x) != Fraction(y):
                return False
        except (ValueError, ZeroDivisionError):
            if x != y:
                return False
    return True


def _tidy(steps: list[str], problem_text: str) -> list[str]:
    """
    Strip the noise MalruleLib traces carry so working reads like working.

    Two artefacts show up almost everywhere: the first step restates the
    problem, which the interface already displays above the trace, and the
    final answer is emitted twice because the algorithms report a result and
    then a simplified result that is often identical.

    Both are harmless in a benchmark CSV and both look like sloppiness when a
    student is reading the lines one at a time. The same rules are applied to
    the correct and buggy traces so the two stay aligned and the divergence
    index still means what it says.
    """
    problem = _normalise(problem_text).lower()
    cleaned: list[str] = []

    for i, step in enumerate(steps):
        text = _normalise(step)
        if not text:
            continue
        if i == 0:
            bare = text.lower()
            if bare == problem or bare.startswith("problem:") or bare in problem:
                continue
        if cleaned and cleaned[-1] == text:
            continue  # the repeated final answer
        cleaned.append(text)

    return cleaned or [_normalise(s) for s in steps if _normalise(s)]


def divergence_index(correct: list[str], buggy: list[str]) -> Optional[int]:
    """
    First index at which the two step sequences differ.

    Returns None when one sequence is a prefix of the other with no conflicting
    step — that means the bug never surfaced in the working, which makes the
    trace unusable for teaching even if the final answers differ.
    """
    for i in range(min(len(correct), len(buggy))):
        if _normalise(correct[i]) != _normalise(buggy[i]):
            return i
    return None


def build(malrule_id: str, seed: int, level: int = 5, template: Optional[str] = None,
          verbose: bool = False) -> Trace:
    """Execute both algorithms on one generated problem and pair the results."""
    spec = registry.get(malrule_id)
    generator, malrule, correct = registry.instantiate(malrule_id, level=level)

    problem = (
        generator.generate(seed=seed, template=template)
        if template is not None
        else generator.generate(seed=seed)
    )

    malrule_solution = malrule.solve(problem)
    correct_solution = correct.solve(problem)

    correct_steps = _tidy(correct_solution.steps, problem.text)
    malrule_steps = _tidy(malrule_solution.steps, problem.text)

    correct_verbose: list[str] = []
    malrule_verbose: list[str] = []
    if verbose:
        try:
            correct_verbose = [str(s) for s in correct.solve(problem, verbose=True).steps]
            malrule_verbose = [str(s) for s in malrule.solve(problem, verbose=True).steps]
        except Exception:
            pass

    correct_answer = str(correct_solution.answer)
    malrule_answer = str(malrule_solution.answer)

    return Trace(
        malrule_id=malrule_id,
        malrule_name=spec.name,
        category=spec.category,
        problem_text=problem.text,
        operation=getattr(problem, "operation", ""),
        operands=list(getattr(problem, "operands", [])),
        correct_steps=correct_steps,
        malrule_steps=malrule_steps,
        correct_answer=correct_answer,
        malrule_answer=malrule_answer,
        answers_differ=not answers_equivalent(correct_answer, malrule_answer),
        divergence_index=divergence_index(correct_steps, malrule_steps),
        seed=seed,
        template=template,
        correct_steps_verbose=correct_verbose,
        malrule_steps_verbose=malrule_verbose,
    )


def build_usable(malrule_id: str, seed: int, level: int = 5, attempts: int = 12,
                 **kwargs) -> Optional[Trace]:
    """
    Build a trace that is actually teachable, retrying across seeds.

    Callers that put a trace in front of a student should use this, never
    `build` directly — a coincidentally-correct malrule shown as a mistake
    destroys the student's trust in the diagnosis.
    """
    for offset in range(attempts):
        trace = build(malrule_id, seed=seed + offset, level=level, **kwargs)
        if trace.is_usable:
            return trace
    return None


def transfer(malrule_id: str, seed: int, exclude_problem: str, level: int = 5,
             attempts: int = 24) -> Optional[Trace]:
    """
    A different problem that triggers the same bug.

    This is how DARPAN verifies a repair rather than trusting it: same
    misconception, new surface. If the student still cannot spot it, the bug
    survived and the tracer should not mark it repaired.
    """
    target = _normalise(exclude_problem)
    for offset in range(attempts):
        trace = build(malrule_id, seed=seed + 1000 + offset, level=level)
        if trace.is_usable and _normalise(trace.problem_text) != target:
            return trace
    return None
