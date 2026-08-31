"""
Make simulated student work realistically messy.

The symbolic diagnoser is near-perfect on clean MalruleLib traces, but clean
traces are not what students produce. Real work has slips layered on top of the
misconception, skipped steps, and reordering. This module models that, so we can
measure where exact symbolic matching breaks down — and therefore where a
learned model genuinely earns its place rather than being added for show.

Every perturbation preserves the underlying misconception. The bug is still the
bug; only the surface is degraded.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class StudentWork:
    """What we actually receive from a student, as opposed to a clean trace."""

    answer: str
    steps: list[str]
    perturbations: list[str]

    @property
    def is_clean(self) -> bool:
        return not self.perturbations


_DIGIT = re.compile(r"\d")


def _nudge_number(text: str, rng: random.Random) -> str:
    """Change one digit — an arithmetic slip on top of the conceptual error."""
    positions = [m.start() for m in _DIGIT.finditer(text)]
    if not positions:
        return text
    i = rng.choice(positions)
    old = int(text[i])
    new = rng.choice([d for d in range(10) if d != old])
    return text[:i] + str(new) + text[i + 1:]


def slip_in_answer(work: StudentWork, rng: random.Random) -> StudentWork:
    """Student applies the bug correctly, then miscalculates the final answer."""
    return StudentWork(
        answer=_nudge_number(work.answer, rng),
        steps=work.steps,
        perturbations=work.perturbations + ["slip_in_answer"],
    )


def slip_in_step(work: StudentWork, rng: random.Random) -> StudentWork:
    """An arithmetic error in the middle of otherwise buggy-but-consistent work."""
    if len(work.steps) < 2:
        return work
    steps = list(work.steps)
    i = rng.randrange(1, len(steps))
    steps[i] = _nudge_number(steps[i], rng)
    return StudentWork(work.answer, steps, work.perturbations + ["slip_in_step"])


def drop_steps(work: StudentWork, rng: random.Random) -> StudentWork:
    """Students skip working they consider obvious."""
    if len(work.steps) <= 2:
        return work
    keep = [s for s in work.steps if rng.random() > 0.35]
    if len(keep) < 2:
        keep = work.steps[:2]
    return StudentWork(work.answer, keep, work.perturbations + ["drop_steps"])


def reorder_steps(work: StudentWork, rng: random.Random) -> StudentWork:
    """Working written out of order, or read out of order from a photo."""
    if len(work.steps) < 3:
        return work
    steps = list(work.steps)
    i = rng.randrange(len(steps) - 1)
    steps[i], steps[i + 1] = steps[i + 1], steps[i]
    return StudentWork(work.answer, steps, work.perturbations + ["reorder_steps"])


def truncate(work: StudentWork, rng: random.Random) -> StudentWork:
    """Student gave up partway, or only wrote the first line and the answer."""
    if len(work.steps) <= 2:
        return work
    n = rng.randint(1, max(1, len(work.steps) // 2))
    return StudentWork(work.answer, work.steps[:n], work.perturbations + ["truncate"])


def answer_only(work: StudentWork, rng: random.Random) -> StudentWork:
    """No working shown at all — the common case on paper homework."""
    return StudentWork(work.answer, [], work.perturbations + ["answer_only"])


PERTURBATIONS: dict[str, Callable[[StudentWork, random.Random], StudentWork]] = {
    "slip_in_answer": slip_in_answer,
    "slip_in_step": slip_in_step,
    "drop_steps": drop_steps,
    "reorder_steps": reorder_steps,
    "truncate": truncate,
    "answer_only": answer_only,
}


def clean(answer: str, steps: list[str]) -> StudentWork:
    return StudentWork(answer=str(answer), steps=[str(s) for s in steps], perturbations=[])


def apply(work: StudentWork, names: list[str], seed: Optional[int] = None) -> StudentWork:
    rng = random.Random(seed)
    for name in names:
        work = PERTURBATIONS[name](work, rng)
    return work


def realistic(work: StudentWork, seed: Optional[int] = None) -> StudentWork:
    """
    A plausible mixture, weighted toward what actually happens: most students
    show partial work, a minority make an additional slip.
    """
    rng = random.Random(seed)
    chosen: list[str] = []
    if rng.random() < 0.45:
        chosen.append("drop_steps")
    if rng.random() < 0.25:
        chosen.append("slip_in_step")
    if rng.random() < 0.15:
        chosen.append("slip_in_answer")
    if rng.random() < 0.15:
        chosen.append("truncate")
    return apply(work, chosen, seed=seed)
