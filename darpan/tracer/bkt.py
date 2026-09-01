"""
Bayesian knowledge tracing, with the latent variable turned around.

Standard BKT tracks P(student has mastered skill k). Every intelligent tutoring
system does this, and it is the right model when what you care about is what a
student knows.

DARPAN cares about what a student is still getting wrong, so the latent state
here is P(student still holds bug b). The distinction is not cosmetic:

  Mastery decays toward "knows it" and treats every error as noise around that.
  Bug persistence decays toward "no longer runs this procedure" and treats a
  correct answer as the noisy signal, because a student can get a question
  right while still holding the misconception. They just met numbers where the
  bug happens not to bite.

That is exactly the case a mastery model reads as progress and this one does
not, and it is why the transfer problem exists: same bug, new surface.

The four parameters keep their usual meanings, re-expressed for a bug:

  prior    P(holds the bug) before any evidence
  repair   P(the bug is removed by one repair session)
  slip     P(answers correctly | still holds the bug)
  guess    P(makes the error | no longer holds the bug), i.e. a genuine slip

No external dependency. The BKT update is a few lines of arithmetic, and
writing it out keeps the semantics visible rather than buried in a library
call that assumes the mastery framing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable, Optional


# Defaults chosen to be defensible rather than tuned, since we have no real
# student logs yet. They say: assume a diagnosed bug is probably held, assume
# one good repair session usually works but not always, and allow generous
# room for a student to get a question right while still holding the bug.
DEFAULT_PRIOR = 0.85
DEFAULT_REPAIR = 0.45
DEFAULT_SLIP = 0.25
DEFAULT_GUESS = 0.10


@dataclass
class BugParams:
    prior: float = DEFAULT_PRIOR
    repair: float = DEFAULT_REPAIR
    slip: float = DEFAULT_SLIP
    guess: float = DEFAULT_GUESS


@dataclass
class Observation:
    """One encounter with a problem that could expose a given bug."""

    made_error: bool          # did they run the faulty procedure again
    repaired: bool = False    # did they complete a repair session this encounter
    at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    note: str = ""


@dataclass
class BugState:
    """Belief about one bug, for one student, over time."""

    bug_id: str
    p_holds: float
    history: list[Observation] = field(default_factory=list)
    curve: list[float] = field(default_factory=list)

    @property
    def is_repaired(self) -> bool:
        """
        Below this, we stop asking the student about it.

        0.2 rather than something tighter because the cost of the two errors is
        not symmetric: re-testing a bug a student has actually fixed is mildly
        annoying, while declaring a live misconception dead means it goes
        unaddressed until it surfaces in an exam.
        """
        return self.p_holds < 0.20

    @property
    def encounters(self) -> int:
        return len(self.history)

    def to_dict(self) -> dict:
        return {
            "bug_id": self.bug_id,
            "p_holds": round(self.p_holds, 4),
            "is_repaired": self.is_repaired,
            "encounters": self.encounters,
            "curve": [round(p, 4) for p in self.curve],
            "history": [o.__dict__ for o in self.history],
        }


def posterior(p_holds: float, made_error: bool, params: BugParams) -> float:
    """
    Update the belief given one observation, before any learning is applied.

    Making the error is evidence for still holding the bug; answering correctly
    is evidence against it, but weak evidence, because slip is high.
    """
    if made_error:
        numerator = p_holds * (1.0 - params.slip)
        denominator = numerator + (1.0 - p_holds) * params.guess
    else:
        numerator = p_holds * params.slip
        denominator = numerator + (1.0 - p_holds) * (1.0 - params.guess)

    if denominator <= 0.0:
        return p_holds
    return numerator / denominator


def transition(p_holds: float, repaired: bool, params: BugParams) -> float:
    """Apply the learning step: a completed repair session can remove the bug."""
    if not repaired:
        return p_holds
    return p_holds * (1.0 - params.repair)


class Tracer:
    """Per-student belief over which misconceptions they still hold."""

    def __init__(self, params: Optional[dict[str, BugParams]] = None) -> None:
        self._params = params or {}
        self._students: dict[str, dict[str, BugState]] = {}

    def params_for(self, bug_id: str) -> BugParams:
        return self._params.get(bug_id, BugParams())

    def state(self, student_id: str, bug_id: str) -> BugState:
        bugs = self._students.setdefault(student_id, {})
        if bug_id not in bugs:
            prior = self.params_for(bug_id).prior
            bugs[bug_id] = BugState(bug_id=bug_id, p_holds=prior, curve=[prior])
        return bugs[bug_id]

    def observe(self, student_id: str, bug_id: str, made_error: bool,
                repaired: bool = False, note: str = "") -> BugState:
        """Record one encounter and update the belief."""
        params = self.params_for(bug_id)
        st = self.state(student_id, bug_id)

        st.p_holds = transition(
            posterior(st.p_holds, made_error, params), repaired, params
        )
        st.history.append(Observation(made_error=made_error, repaired=repaired, note=note))
        st.curve.append(st.p_holds)
        return st

    def profile(self, student_id: str) -> list[BugState]:
        """Everything we believe about one student, most live bug first."""
        return sorted(
            self._students.get(student_id, {}).values(),
            key=lambda s: s.p_holds,
            reverse=True,
        )

    def live_bugs(self, student_id: str) -> list[BugState]:
        return [s for s in self.profile(student_id) if not s.is_repaired]

    def repaired_bugs(self, student_id: str) -> list[BugState]:
        return [s for s in self.profile(student_id) if s.is_repaired]

    # -- the teacher's view ------------------------------------------------

    def cohort(self, student_ids: Iterable[str], threshold: float = 0.5) -> dict[str, dict]:
        """
        Which bugs are shared across a class, and by whom.

        This is the whole teacher feature and it costs nothing extra: the same
        per-student beliefs, grouped the other way. "Nine of your thirty-two
        students are running the same faulty fraction rule" is a Monday morning
        that plans itself.
        """
        clusters: dict[str, dict] = {}
        for student_id in student_ids:
            for st in self._students.get(student_id, {}).values():
                if st.p_holds < threshold:
                    continue
                entry = clusters.setdefault(
                    st.bug_id, {"bug_id": st.bug_id, "students": [], "mean_p": 0.0}
                )
                entry["students"].append({"student_id": student_id,
                                          "p_holds": round(st.p_holds, 4)})

        for entry in clusters.values():
            ps = [s["p_holds"] for s in entry["students"]]
            entry["count"] = len(ps)
            entry["mean_p"] = round(sum(ps) / len(ps), 4)

        return dict(sorted(clusters.items(), key=lambda kv: -kv[1]["count"]))

    def snapshot(self) -> dict:
        return {
            sid: {bid: st.to_dict() for bid, st in bugs.items()}
            for sid, bugs in self._students.items()
        }
