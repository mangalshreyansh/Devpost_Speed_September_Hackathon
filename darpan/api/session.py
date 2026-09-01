"""
One student's repair session, held in memory.

A session is the unit the interface works in: a problem the student got wrong, a
diagnosed misconception, a peer who holds it, and the conversation that repairs
it. Everything the engine and the dialogue layer already know how to do gets
stitched together here.

State lives in a process dictionary. That is the right call for a demo and an
honest limitation: restarting the server loses in-flight sessions. Nothing here
is hard to move behind Redis when it needs to be, because the session object is
plain data.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from diagnosis import executable
from dialogue import Belief, Judgement, PeerState, Verbalizer, resolve, update
from dialogue.score import Scorer
from engine import registry, trace as trace_mod
from engine.trace import Trace


@dataclass
class Turn:
    """One exchange, kept so the interface can replay the conversation."""

    speaker: str          # "student" | "arjun"
    text: str
    belief: str
    depth: Optional[int] = None
    source: str = ""      # "template" | "model", for the audit trail
    at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Session:
    id: str
    student_id: str
    malrule_id: str
    diagnosis: list[dict]
    student_trace: Trace       # the problem the student themselves got wrong
    peer_trace: Trace          # a fresh problem, same bug, for Arjun to get wrong
    state: PeerState
    diagnosis_mode: str = "exact"
    turns: list[Turn] = field(default_factory=list)
    transfer_trace: Optional[Trace] = None
    transfer_passed: Optional[bool] = None

    def to_dict(self) -> dict:
        spec = registry.get(self.malrule_id)
        return {
            "session_id": self.id,
            "student_id": self.student_id,
            "malrule": {
                "id": spec.id,
                "name": spec.name,
                "category": spec.display_category,
                "description": spec.description,
            },
            "student_problem": _trace_public(self.student_trace, reveal=False),
            "peer_problem": _trace_public(self.peer_trace, reveal=self.state.is_repaired),
            "diagnosis": self.diagnosis,
            "diagnosis_mode": self.diagnosis_mode,
            "belief": self.state.belief.value,
            "is_repaired": self.state.is_repaired,
            "turn": self.state.turn,
            "challenges": self.state.challenges,
            "best_depth": self.state.best_depth,
            "turns": [t.__dict__ for t in self.turns],
            "transfer": (
                {
                    "problem": self.transfer_trace.problem_text,
                    "passed": self.transfer_passed,
                }
                if self.transfer_trace
                else None
            ),
        }


def _trace_public(t: Trace, reveal: bool) -> dict:
    """
    What the browser is allowed to know.

    The correct answer and the correct working are withheld until Arjun is
    repaired. Shipping them to the client early would put the answer one
    devtools panel away, which defeats the entire premise.
    """
    data = {
        "problem_text": t.problem_text,
        "problem_hash": t.problem_hash,
        "steps": t.malrule_steps,
        "answer": t.malrule_answer,
        "divergence_index": t.divergence_index,
    }
    if reveal:
        data["correct_steps"] = t.correct_steps
        data["correct_answer"] = t.correct_answer
    return data


class SessionStore:
    """
    In-memory session registry with the dialogue machinery wired in.

    Also owns the link into the tracer. Every session is an encounter with a
    misconception, so it is the natural place to record one: the student met
    this bug, and here is what happened. Without that link the tracer would be
    a nice model of nothing.
    """

    def __init__(self, use_model: bool = True, tracer: Optional[object] = None) -> None:
        self._sessions: dict[str, Session] = {}
        self.verbalizer = Verbalizer(use_model=use_model)
        self.scorer = Scorer(use_model=use_model)
        self.tracer = tracer

    # -- lifecycle ---------------------------------------------------------

    def start(self, malrule_id: str, seed: int, student_answer: str,
              student_steps: Optional[list[str]] = None,
              student_id: str = "anon",
              diagnosed_id: Optional[str] = None,
              diagnosis_mode: str = "exact") -> Session:
        """
        Diagnose the student's work, then hand them a peer with the same bug.

        Arjun always gets a *different* problem. Watching him repeat your own
        mistake on the same numbers is a memory test; watching him repeat it on
        new numbers is a diagnosis.
        """
        student_trace = trace_mod.build(malrule_id, seed=seed)
        candidates = executable.diagnose_from_provenance(
            malrule_id, seed, student_answer, student_steps
        )
        # Exact reproduction remains the strongest route. For messy work the
        # hybrid diagnoser may supply an operation-compatible hypothesis; that
        # still routes to executable arithmetic, never model-invented steps.
        explains = [c for c in candidates if c.answer_match]
        compatible_ids = {candidate.malrule_id for candidate in candidates}
        if explains:
            selected_id = explains[0].malrule_id
            selected_mode = "exact"
        elif diagnosed_id and diagnosed_id in compatible_ids:
            selected_id = diagnosed_id
            selected_mode = "ai_hypothesis"
        else:
            selected_id = malrule_id
            selected_mode = "probe"

        peer_trace = trace_mod.transfer(
            selected_id, seed=seed, exclude_problem=student_trace.problem_text
        ) or trace_mod.build_usable(selected_id, seed=seed + 991)

        session = Session(
            id=uuid.uuid4().hex[:12],
            student_id=student_id,
            malrule_id=selected_id,
            diagnosis=[c.to_dict() for c in explains[:5]],
            student_trace=student_trace,
            peer_trace=peer_trace,
            state=PeerState(malrule_id=selected_id),
            diagnosis_mode=selected_mode,
        )

        # The student just ran this faulty procedure. That is an observation,
        # and it is the one that seeds their belief for this bug.
        if self.tracer is not None:
            self.tracer.observe(
                student_id,
                selected_id,
                made_error=True,
                note=(
                    "diagnosed from exact work"
                    if selected_mode == "exact"
                    else "AI-assisted diagnostic hypothesis"
                ),
            )

        opening = self.verbalizer.present(
            peer_trace,
            session.state,
            tentative=session.diagnosis_mode != "exact",
        )
        session.turns.append(
            Turn("arjun", opening.text, session.state.belief.value, source=opening.source)
        )

        self._sessions[session.id] = session
        return session

    def get(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    # -- conversation ------------------------------------------------------

    def message(self, session_id: str, text: str) -> Session:
        """Score what the student said, move Arjun's belief, let him answer."""
        session = self._sessions[session_id]
        if session.state.belief is Belief.RESOLVED:
            return session

        judgement = self.scorer.score(text, session.peer_trace)
        session.turns.append(
            Turn("student", text, session.state.belief.value, depth=judgement.depth)
        )

        update(session.state, judgement)

        if session.state.is_repaired:
            reply = self.verbalizer.concede(session.peer_trace, session.state)
            resolve(session.state)
            # A completed repair is a learning opportunity, not proof. The
            # tracer applies the repair probability; the transfer problem is
            # what actually moves the belief the rest of the way.
            if self.tracer is not None:
                self.tracer.observe(session.student_id, session.malrule_id,
                                    made_error=False, repaired=True,
                                    note=f"repaired in {session.state.turn} turns")
            session.transfer_trace = trace_mod.transfer(
                session.malrule_id,
                seed=session.peer_trace.seed,
                exclude_problem=session.peer_trace.problem_text,
            )
        else:
            reply = self.verbalizer.defend(
                session.peer_trace, session.state, judgement.located_step
            )

        session.turns.append(
            Turn("arjun", reply.text, session.state.belief.value, source=reply.source)
        )
        return session

    def submit_transfer(self, session_id: str, answer: str) -> Session:
        """
        Verify the repair on a fresh problem carrying the same bug.

        This is the difference between a student who understood and one who
        talked their way to agreement.
        """
        session = self._sessions[session_id]
        if session.transfer_trace is None:
            return session
        session.transfer_passed = executable._answers_equal(
            answer, session.transfer_trace.correct_answer
        )
        if self.tracer is not None:
            self.tracer.observe(session.student_id, session.malrule_id,
                                made_error=not session.transfer_passed,
                                note="transfer problem")
        return session
