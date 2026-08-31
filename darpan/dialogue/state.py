"""
Arjun's belief state, and the rules that move it.

The central constraint of DARPAN: Arjun's arithmetic is decided by the symbolic
engine, never by the language model. This module owns *when* his belief changes.
He does not become correct because a model felt persuaded — he becomes correct
when the student's explanation clears a measured bar.

That is what makes his misconception faithful across a whole conversation, and
it is the property eval/faithfulness.py exists to measure.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Belief(Enum):
    """How firmly Arjun still holds the bug."""

    CONFIDENT = "confident"    # presents his working, sees nothing wrong
    CHALLENGED = "challenged"  # student pointed somewhere; he wants a reason
    WAVERING = "wavering"      # partial explanation landed; he half-sees it
    CONVINCED = "convinced"    # the principle was named; he accepts it
    RESOLVED = "resolved"      # he has reworked it correctly and it's over

    @property
    def still_buggy(self) -> bool:
        """Whether his arithmetic must still come from the malrule."""
        return self in (Belief.CONFIDENT, Belief.CHALLENGED, Belief.WAVERING)


@dataclass
class Judgement:
    """
    The scorer's typed verdict on one student explanation.

    Deliberately small and ordinal. A richer schema would be harder for a small
    model to fill reliably, and these four fields are all the state machine needs.
    """

    located_step: Optional[int] = None   # which step they pointed at, if any
    step_is_correct: bool = False        # did they point at the real divergence
    named_principle: bool = False        # did they state the underlying rule
    depth: int = 0                       # 0 vague .. 3 complete
    quoted: str = ""                     # the part of their words that earned it

    @property
    def is_substantive(self) -> bool:
        return self.depth >= 2 or (self.step_is_correct and self.named_principle)


@dataclass
class PeerState:
    """Everything about Arjun in one conversation."""

    malrule_id: str
    belief: Belief = Belief.CONFIDENT
    turn: int = 0
    challenges: int = 0              # times the student pointed at a step
    correct_locations: int = 0       # times they pointed at the right one
    best_depth: int = 0
    history: list[Judgement] = field(default_factory=list)

    @property
    def is_repaired(self) -> bool:
        return self.belief in (Belief.CONVINCED, Belief.RESOLVED)

    @property
    def student_effort(self) -> int:
        """Turns the student spent actually diagnosing, not chatting."""
        return self.challenges


# How many substantive pushes it takes at each depth. Arjun is stubborn, but
# not infinitely so -- a student who has clearly understood should not be made
# to repeat themselves, and one who is guessing should not be handed the answer.
_ADVANCE = {
    0: None,               # vague: no movement, he pushes back
    1: Belief.CHALLENGED,  # located a step, gave no reason
    2: Belief.WAVERING,    # partial reasoning
    3: Belief.CONVINCED,   # named the principle
}


def update(state: PeerState, judgement: Judgement) -> PeerState:
    """
    Advance Arjun's belief given one scored student explanation.

    Rules, in order:
      - Belief only ever moves forward. Arjun does not un-learn.
      - A vague explanation moves nothing, however many times it is repeated.
      - Pointing at the right step with the right principle convinces him at once.
      - Two separate substantive-but-incomplete explanations also convince him;
        a student who has got there twice has got there.
    """
    state.turn += 1
    state.history.append(judgement)
    state.best_depth = max(state.best_depth, judgement.depth)

    if judgement.located_step is not None:
        state.challenges += 1
        if judgement.step_is_correct:
            state.correct_locations += 1

    if state.belief in (Belief.CONVINCED, Belief.RESOLVED):
        return state

    target = _ADVANCE.get(judgement.depth)

    if judgement.step_is_correct and judgement.named_principle:
        target = Belief.CONVINCED

    substantive = sum(1 for j in state.history if j.is_substantive)
    if substantive >= 2:
        target = Belief.CONVINCED

    if target is not None and _rank(target) > _rank(state.belief):
        state.belief = target

    return state


def resolve(state: PeerState) -> PeerState:
    """Mark the repair complete after Arjun has reworked the problem correctly."""
    if state.belief is Belief.CONVINCED:
        state.belief = Belief.RESOLVED
    return state


_ORDER = [Belief.CONFIDENT, Belief.CHALLENGED, Belief.WAVERING,
          Belief.CONVINCED, Belief.RESOLVED]


def _rank(belief: Belief) -> int:
    return _ORDER.index(belief)
