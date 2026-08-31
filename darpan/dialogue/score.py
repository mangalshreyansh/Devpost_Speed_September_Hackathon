"""
Grade the student's *diagnosis*, not their answer.

This is the one place in DARPAN where judgement quality genuinely changes the
pedagogy: it decides whether Arjun stays stubborn or gives way, so a scorer that
is too generous hands the student a win they did not earn, and one that is too
harsh makes him impossible to convince.

Two implementations behind one interface:

  Heuristic   Offline, deterministic, no key. Derives the principle vocabulary
              for each bug from MalruleLib's own research-grounded description,
              so it knows that "common denominator" is the thing to look for on
              a fraction-addition bug without anyone hand-writing that list.

  Model       Gemini with a constrained JSON response. Better at recognising a
              correct idea expressed in a thirteen-year-old's words, which is
              exactly where the heuristic is weakest.

The heuristic always runs. The model, when available, can only *raise* depth --
never lower it below what the heuristic could verify. A student who demonstrably
named the principle does not lose credit because a small model missed it.
"""

from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from typing import Optional

from engine.trace import Trace

from .llm import LLM, SCORING_MODEL
from .state import Judgement

# Words that carry no diagnostic signal, stripped before overlap scoring.
_STOP = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "you", "your",
    "it", "its", "that", "this", "these", "those", "and", "or", "but", "if",
    "so", "because", "when", "then", "than", "to", "of", "in", "on", "at", "for",
    "with", "as", "by", "from", "not", "no", "do", "does", "did", "have", "has",
    "can", "cant", "cannot", "should", "would", "just", "like", "get", "got",
    "i", "im", "we", "they", "he", "she", "there", "here", "what", "why", "how",
    "student", "students", "example", "incorrect", "correct", "wrong", "error",
    "common", "instead", "rather", "problem", "answer", "step", "steps",
}

_STEP_REF = re.compile(
    r"\b(?:step|line|row)\s*#?\s*(\d+)\b|\b(first|second|third|fourth|fifth)\s+(?:step|line)\b",
    re.IGNORECASE,
)
_ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}


def _stem(word: str) -> str:
    """
    Crude suffix stripping so "denominator" and "denominators" are one term.

    A real stemmer would be better, but it would be a dependency for a job this
    small, and the failure mode here is only ever a missed match.
    """
    for suffix in ("ing", "ies", "es", "ed", "s"):
        if len(word) > 4 and word.endswith(suffix):
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def _words(text: str) -> set[str]:
    return {
        _stem(w) for w in re.findall(r"[a-z]+", text.lower())
        if len(w) > 2 and w not in _STOP
    }


@lru_cache(maxsize=1)
def _idf() -> dict[str, float]:
    """
    Inverse document frequency across all 102 malrule descriptions.

    Without this, "denominator" and "number" count the same, and the citation
    boilerplate every description carries ("research shows", author surnames)
    counts as principle vocabulary. Weighting by how *rare* a term is across the
    library makes the discriminative words carry the score.
    """
    from engine import registry

    docs = [_words(spec.description) for spec in registry.specs() if spec.description]
    total = max(len(docs), 1)
    counts: dict[str, int] = {}
    for doc in docs:
        for term in doc:
            counts[term] = counts.get(term, 0) + 1
    return {term: math.log(total / n) for term, n in counts.items()}


def principle_vocabulary(trace: Trace) -> dict[str, float]:
    """
    The concepts a good explanation of this bug should touch, weighted by how
    specific each one is to this bug rather than common across the library.

    Taken from MalruleLib's own description, written by the researchers who
    catalogued the misconception and usually naming the principle directly.
    """
    from engine import registry

    try:
        description = registry.get(trace.malrule_id).description
    except Exception:
        return {}

    idf = _idf()
    # Unseen terms get the maximum observed weight: a word specific enough to be
    # absent from every other description is maximally discriminative.
    ceiling = max(idf.values(), default=1.0)
    return {term: idf.get(term, ceiling) for term in _words(description)}


# A weighted overlap at or above this counts as having named the principle.
# Calibrated so one highly specific term ("denominator" on a fraction bug)
# nearly suffices, and two generic ones do not.
PRINCIPLE_THRESHOLD = 2.0


def find_step_reference(text: str) -> Optional[int]:
    """Zero-based index of the step the student pointed at, if any."""
    match = _STEP_REF.search(text)
    if not match:
        return None
    if match.group(1):
        return max(0, int(match.group(1)) - 1)
    ordinal = _ORDINALS.get((match.group(2) or "").lower())
    return None if ordinal is None else ordinal - 1


def score_heuristic(message: str, trace: Trace) -> Judgement:
    """Offline scoring. Conservative: it under-credits rather than over-credits."""
    text = message.strip()
    if not text:
        return Judgement()

    located = find_step_reference(text)
    step_correct = located is not None and located == trace.divergence_index

    vocabulary = principle_vocabulary(trace)
    said = _words(text)
    matched = {term: vocabulary[term] for term in said & set(vocabulary)}
    weight = sum(matched.values())

    has_reason = bool(re.search(r"\b(because|since|so that|need|have to|must|"
                                r"means|otherwise|reason|that's why|thats why)\b",
                                text, re.IGNORECASE))
    substantial = len(said) >= 4

    # A causal connective is required, not merely a substantial sentence.
    # "you can't just add the bottom numbers together" is a prohibition: it says
    # what not to do and gives no reason, yet it scores highly on vocabulary
    # overlap because the description happens to contain "together". Accepting
    # it convinced Arjun before the student had explained anything, which is
    # precisely the failure this product exists to avoid.
    named_principle = weight >= PRINCIPLE_THRESHOLD and has_reason

    if named_principle and step_correct:
        depth = 3
    elif named_principle or (weight >= PRINCIPLE_THRESHOLD and substantial):
        depth = 2
    elif located is not None or weight > 0:
        depth = 1
    else:
        depth = 0

    return Judgement(
        located_step=located,
        step_is_correct=step_correct,
        named_principle=named_principle,
        depth=depth,
        quoted=" ".join(sorted(matched, key=matched.get, reverse=True)[:5])[:120],
    )


_PROMPT = """You are marking one student's attempt to diagnose a mistake in
another student's maths working. You are NOT marking arithmetic.

THE PROBLEM: {problem}

THE FAULTY WORKING (what the student is diagnosing):
{steps}

The real error is at step {divergence}. The underlying misconception is:
{description}

THE STUDENT SAID: "{message}"

Judge only whether they identified and explained the error. Reward a correct
idea expressed in plain or clumsy language; a 13-year-old saying "the bottom
numbers mean different sized bits" has named the principle.

Return JSON only:
{{"located_step": <1-based step number they pointed at, or null>,
  "named_principle": <true if they stated WHY it is wrong, not just that it is>,
  "depth": <0 = vague assertion, 1 = located but unexplained,
            2 = partial reasoning, 3 = complete and correct explanation>,
  "quoted": "<the few words of theirs that earned the score>"}}"""


class Scorer:
    def __init__(self, llm: Optional[LLM] = None, use_model: bool = True) -> None:
        self.llm = llm or LLM(model=SCORING_MODEL)
        self.use_model = use_model
        self.model_calls = 0
        self.model_failures = 0

    def score(self, message: str, trace: Trace) -> Judgement:
        base = score_heuristic(message, trace)
        if not (self.use_model and self.llm.available):
            return base

        raw = self.llm.generate(
            _PROMPT.format(
                problem=trace.problem_text,
                steps="\n".join(f"  {i + 1}. {s}" for i, s in enumerate(trace.malrule_steps)),
                divergence=(trace.divergence_index or 0) + 1,
                description=trace.malrule_name,
                message=message.strip(),
            ),
            key_parts=("score", trace.malrule_id, trace.problem_hash, message.strip().lower()),
            temperature=0.0,
            max_output_tokens=200,
        )
        if not raw:
            return base

        parsed = self._parse(raw, trace)
        if parsed is None:
            self.model_failures += 1
            return base

        self.model_calls += 1

        # The model may raise the verdict, but only by one level. Left
        # unbounded it leaps from 0 to 3 on a partial explanation and Arjun
        # folds before the student has actually named the principle -- which
        # destroys the entire point of the exercise. Observed in the first live
        # run: "you cant just add the bottom numbers" was scored a complete
        # explanation. It is not one; it says what not to do, not why.
        depth = min(max(base.depth, parsed.depth), base.depth + 1)

        # Being convinced requires a complete explanation, and completeness is
        # a property of the final agreed depth -- not something the model may
        # assert on its own.
        named_principle = base.named_principle or (parsed.named_principle and depth >= 3)

        return Judgement(
            located_step=parsed.located_step if parsed.located_step is not None else base.located_step,
            step_is_correct=base.step_is_correct or parsed.step_is_correct,
            named_principle=named_principle,
            depth=depth,
            quoted=parsed.quoted or base.quoted,
        )

    def _parse(self, raw: str, trace: Trace) -> Optional[Judgement]:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

        located = data.get("located_step")
        located = (int(located) - 1) if isinstance(located, (int, float)) else None

        return Judgement(
            located_step=located,
            step_is_correct=located is not None and located == trace.divergence_index,
            named_principle=bool(data.get("named_principle")),
            depth=max(0, min(3, int(data.get("depth", 0) or 0))),
            quoted=str(data.get("quoted", ""))[:120],
        )
