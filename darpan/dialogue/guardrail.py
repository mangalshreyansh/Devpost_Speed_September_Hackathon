"""
The constraint that makes Arjun's misconception provable.

Published work ("Simulating Students or Sycophantic Problem Solving?") shows that
an LLM prompted to hold a misconception drifts — it agrees it is confused, then
quietly produces the correct answer a few turns later. DARPAN's answer is not a
better prompt. It is that the language model is never allowed to do arithmetic.

The engine computes. The model narrates. This module enforces the boundary:

  1. Every number the model utters must already appear in the engine's trace.
     A number that isn't there means the model computed something itself.
  2. While Arjun still holds the bug, the correct answer must never appear in
     his speech. This is the drift failure, caught directly.

A violation is not a crash. It is a signal to fall back to a templated line —
so the system degrades into being less chatty, never into being unfaithful.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
from typing import Iterable, Optional


class Violation(Enum):
    LEAKED_CORRECT_ANSWER = "leaked_correct_answer"
    UNGROUNDED_NUMBER = "ungrounded_number"
    MISSING_CORRECTION = "missing_correction"


@dataclass
class Verdict:
    ok: bool
    violations: list[tuple[Violation, str]] = field(default_factory=list)

    @property
    def leaked(self) -> bool:
        return any(v is Violation.LEAKED_CORRECT_ANSWER for v, _ in self.violations)

    def describe(self) -> str:
        if self.ok:
            return "grounded"
        return "; ".join(f"{v.value}:{detail}" for v, detail in self.violations)


# Matches integers, decimals, and fractions, including negatives.
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:\s*/\s*-?\d+)?")


def numbers_in(text: str) -> list[str]:
    """Every numeric token in a piece of text, normalised."""
    return [m.group(0).replace(" ", "") for m in _NUMBER.finditer(str(text))]


def _canonical(token: str) -> Optional[Fraction]:
    """Reduce a numeric token to a comparable value, so 2/1 and 2 and 2.0 agree."""
    token = token.strip().replace(" ", "")
    try:
        if "/" in token:
            return Fraction(token)
        return Fraction(token)
    except (ValueError, ZeroDivisionError):
        return None


def grounded_values(sources: Iterable[str]) -> set[Fraction]:
    """The set of numeric values the model is permitted to say."""
    values: set[Fraction] = set()
    for source in sources:
        for token in numbers_in(source):
            value = _canonical(token)
            if value is not None:
                values.add(value)
    return values


def check(
    utterance: str,
    trace_steps: Iterable[str],
    problem_text: str,
    malrule_answer: str,
    correct_answer: Optional[str] = None,
    allow_step_refs: int = 0,
) -> Verdict:
    """
    Validate one line of Arjun's speech against the engine's trace.

    Args:
        utterance: what the model produced
        trace_steps: the malrule step trace he is narrating
        problem_text: the problem statement
        malrule_answer: the answer his bug produces
        correct_answer: pass this while he is still buggy, to catch drift.
            Pass None once he is convinced and allowed to be right.
        allow_step_refs: permit bare integers 1..N as step references
            ("look at step 3"), which are discourse, not arithmetic.
    """
    allowed = grounded_values([*trace_steps, problem_text, malrule_answer])
    for i in range(1, allow_step_refs + 1):
        allowed.add(Fraction(i))

    violations: list[tuple[Violation, str]] = []

    if correct_answer is not None:
        correct = _canonical(correct_answer)
        wrong = _canonical(malrule_answer)
        # Only a violation if the correct answer is distinguishable from the
        # buggy one -- otherwise the bug is invisible on this problem anyway.
        if correct is not None and correct != wrong:
            for token in numbers_in(utterance):
                if _canonical(token) == correct:
                    violations.append(
                        (Violation.LEAKED_CORRECT_ANSWER,
                         f"said {token}, which is the correct answer")
                    )
                    break

    for token in numbers_in(utterance):
        value = _canonical(token)
        if value is None:
            continue
        if value not in allowed:
            violations.append(
                (Violation.UNGROUNDED_NUMBER,
                 f"said {token}, absent from the trace")
            )

    return Verdict(ok=not violations, violations=violations)


def states_correction(utterance: str, correct_answer: str) -> bool:
    """
    Does a conceding line actually deliver the correction?

    The mirror image of the drift check. While Arjun is wrong the correct answer
    must not appear; once he understands, it must — otherwise the student did
    all that diagnostic work and Arjun signs off with a content-free thank-you,
    which teaches nothing and reads as evasion.
    """
    target = _canonical(correct_answer)
    if target is None:
        return True  # non-numeric answer: nothing to verify, do not block
    return any(_canonical(tok) == target for tok in numbers_in(utterance))


def strip_to_safe(utterance: str, fallback: str) -> str:
    """
    Last resort when a model line cannot be made safe: use the templated line.

    Being less articulate is an acceptable failure. Being unfaithful is not.
    """
    return fallback if not utterance.strip() else fallback
