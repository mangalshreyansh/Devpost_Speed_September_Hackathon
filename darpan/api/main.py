"""
DARPAN HTTP API.

Thin. All the thinking lives in engine/, diagnosis/ and dialogue/; this layer
only translates between HTTP and those.

Run:  uvicorn api.main:app --reload --port 8000
"""

from __future__ import annotations

import os
import random
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from diagnosis import executable
from diagnosis.hybrid import HybridDiagnoser
from engine import registry, trace as trace_mod
from tracer import seed_demo_class, summarise

from .session import SessionStore

app = FastAPI(
    title="DARPAN",
    description="An AI classmate that makes your mistakes, so you have to fix them.",
    version="0.1.0",
)

# Local dev plus whatever the deployed frontend turns out to be. Set
# DARPAN_ALLOWED_ORIGINS to a comma-separated list in production rather than
# opening this to "*", which would let any page on the internet drive the API.
_origins = [o.strip() for o in os.environ.get(
    "DARPAN_ALLOWED_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000",
).split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

# The demo class. Every number in it is generated, and the API says so on every
# response rather than letting a screenshot imply we have classroom data.
# A real student who uses the app joins the same tracer, so their own bugs
# appear in the teacher view alongside the generated ones.
_tracer, _student_ids, _names = seed_demo_class(size=30)

store = SessionStore(use_model=True, tracer=_tracer)
hybrid_diagnoser = HybridDiagnoser(use_model=True)


# ---------------------------------------------------------------------------
# schemas
# ---------------------------------------------------------------------------

class ProblemOut(BaseModel):
    malrule_id: str
    malrule_name: str
    category: str
    seed: int
    problem_text: str
    problem_hash: str
    step_count: int = Field(description="How many steps the correct method takes")


class DiagnoseIn(BaseModel):
    malrule_id: str
    seed: int
    answer: str
    steps: Optional[list[str]] = None


class StartIn(DiagnoseIn):
    # Supplied by the browser and kept in localStorage. Deliberately not an
    # account: the point is continuity of the misconception profile, and asking
    # a 13-year-old to sign up before they can be told what they got wrong
    # would lose most of them at the first screen.
    student_id: str = "anon"
    diagnosed_id: Optional[str] = None
    diagnosis_mode: str = "exact"


class MessageIn(BaseModel):
    text: str


class TransferIn(BaseModel):
    answer: str


# ---------------------------------------------------------------------------
# catalogue
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "malrules": len(registry.specs()),
        "categories": len(registry.by_category()),
        "model_available": store.verbalizer.llm.available,
        "cache": store.verbalizer.llm.cache.stats,
    }


@app.get("/api/malrules")
def malrules() -> list[dict]:
    """The full misconception catalogue, grouped for the teacher view."""
    return [
        {
            "id": s.id,
            "name": s.name,
            "category": s.category,
            "display_category": s.display_category,
            "description": s.description,
        }
        for s in registry.specs()
    ]


@app.get("/api/problem", response_model=ProblemOut)
def problem(malrule_id: Optional[str] = None, seed: Optional[int] = None) -> ProblemOut:
    """
    Serve a problem that is capable of exposing a given misconception.

    Uses build_usable rather than build, so we never hand a student a problem on
    which the bug happens to produce the right answer.
    """
    if malrule_id is None:
        malrule_id = random.choice([s.id for s in registry.specs()])
    if malrule_id not in {s.id for s in registry.specs()}:
        raise HTTPException(404, f"unknown malrule: {malrule_id}")

    seed = seed if seed is not None else random.randint(1, 10_000)
    t = trace_mod.build_usable(malrule_id, seed=seed)
    if t is None:
        raise HTTPException(422, f"no teachable problem for {malrule_id}")

    spec = registry.get(malrule_id)
    return ProblemOut(
        malrule_id=malrule_id,
        malrule_name=spec.name,
        category=spec.display_category,
        seed=t.seed,
        problem_text=t.problem_text,
        problem_hash=t.problem_hash,
        step_count=len(t.correct_steps),
    )


# ---------------------------------------------------------------------------
# diagnosis
# ---------------------------------------------------------------------------

@app.post("/api/diagnose")
def diagnose(body: DiagnoseIn) -> dict:
    """
    Identify the procedure the student ran.

    Returns an empty candidate list when no known bug explains the work. That is
    a real answer, not a failure: it usually means an arithmetic slip rather
    than a misconception, and the interface should say so rather than invent a
    diagnosis to fill the space.
    """
    t = trace_mod.build(body.malrule_id, seed=body.seed)
    candidates = executable.diagnose_from_provenance(
        body.malrule_id, body.seed, body.answer, body.steps
    )
    correct = executable._answers_equal(body.answer, t.correct_answer)

    # A candidate only counts as a diagnosis if it actually REPRODUCES the
    # student's answer. Ranking alone is not evidence: every candidate gets a
    # score, so the best of a bad set still comes back first, and naming a
    # misconception the student did not commit is worse than saying nothing.
    # It tells them they hold a faulty rule when they made an arithmetic slip,
    # and it burns the credibility the whole product runs on.
    explains = [c for c in candidates if c.answer_match]

    if correct:
        diagnosed = None
        mode = "correct"
    elif explains:
        diagnosed = explains[0].to_dict()
        diagnosed.update({
            "match_type": "exact",
            "confidence": 1.0,
            "learner_summary": "Your working follows a repeatable mathematical pattern.",
            "evidence": "The executable rule reproduced your final answer.",
        })
        mode = "exact"
    else:
        hypothesis = hybrid_diagnoser.infer(t, body.answer, body.steps, candidates)
        selected = next(
            (candidate for candidate in candidates if candidate.malrule_id == hypothesis.malrule_id),
            None,
        )
        if selected is None:
            routed = executable.diagnose(
                t,
                body.answer,
                body.steps,
                restrict_to=[hypothesis.malrule_id],
            )
            selected = routed[0] if routed else None

        diagnosed = selected.to_dict() if selected is not None else {
            "malrule_id": hypothesis.malrule_id,
            "name": registry.get(hypothesis.malrule_id).name,
            "description": registry.get(hypothesis.malrule_id).description,
            "predicted_answer": "",
            "answer_match": False,
            "step_similarity": 0.0,
            "score": 0.0,
            "divergence_index": None,
        }
        diagnosed.update({
            "match_type": "ai_hypothesis",
            "confidence": hypothesis.confidence,
            "learner_summary": hypothesis.learner_summary,
            "evidence": hypothesis.evidence,
            "analysis_source": hypothesis.source,
        })
        mode = "ai_hypothesis"

    return {
        "is_correct": correct,
        "candidates": [diagnosed] if diagnosed else [],
        "diagnosed": diagnosed,
        "diagnosis_mode": mode,
        "explanation": "correct" if correct else mode,
    }


# ---------------------------------------------------------------------------
# repair session
# ---------------------------------------------------------------------------

@app.post("/api/session")
def start_session(body: StartIn) -> dict:
    session = store.start(
        body.malrule_id,
        body.seed,
        body.answer,
        body.steps,
        student_id=body.student_id,
        diagnosed_id=body.diagnosed_id,
        diagnosis_mode=body.diagnosis_mode,
    )
    return session.to_dict()


@app.get("/api/session/{session_id}")
def get_session(session_id: str) -> dict:
    session = store.get(session_id)
    if session is None:
        raise HTTPException(404, "session not found")
    return session.to_dict()


@app.post("/api/session/{session_id}/message")
def send_message(session_id: str, body: MessageIn) -> dict:
    if store.get(session_id) is None:
        raise HTTPException(404, "session not found")
    if not body.text.strip():
        raise HTTPException(422, "empty message")
    return store.message(session_id, body.text).to_dict()


@app.post("/api/session/{session_id}/transfer")
def submit_transfer(session_id: str, body: TransferIn) -> dict:
    if store.get(session_id) is None:
        raise HTTPException(404, "session not found")
    return store.submit_transfer(session_id, body.answer).to_dict()


# ---------------------------------------------------------------------------
# teacher view
# ---------------------------------------------------------------------------

@app.get("/api/cohort")
def cohort(threshold: float = 0.5) -> dict:
    """
    What a class is collectively getting wrong.

    The same per-student beliefs the tracer already holds, grouped the other
    way. A mastery model cannot produce this screen: it can say nine students
    are below threshold, but not which faulty procedure they are running, and
    that is the only part a teacher can plan a lesson around.
    """
    summary = summarise(_tracer, _student_ids, _names, threshold=threshold)
    payload = summary.to_dict()

    # Attach the research metadata so a cluster is actionable rather than a
    # bare identifier.
    for cluster in payload["clusters"]:
        try:
            spec = registry.get(cluster["bug_id"])
            cluster["name"] = spec.name
            cluster["category"] = spec.display_category
            cluster["description"] = spec.description
        except KeyError:
            cluster["name"] = cluster["bug_id"]
            cluster["category"] = ""
            cluster["description"] = ""

    payload["synthetic"] = True
    payload["note"] = "Generated class. Not real student data."
    return payload


@app.get("/api/student/{student_id}")
def student(student_id: str) -> dict:
    """One student's misconception profile, with decay curves."""
    profile = _tracer.profile(student_id)
    if not profile:
        raise HTTPException(404, "no such student in the demo class")

    def enrich(state) -> dict:
        data = state.to_dict()
        try:
            spec = registry.get(state.bug_id)
            data["name"] = spec.name
            data["category"] = spec.display_category
        except KeyError:
            data["name"] = state.bug_id
            data["category"] = ""
        return data

    return {
        "student_id": student_id,
        "name": _names.get(student_id, student_id),
        "live_bugs": [enrich(s) for s in _tracer.live_bugs(student_id)],
        "repaired_bugs": [enrich(s) for s in _tracer.repaired_bugs(student_id)],
        "synthetic": True,
    }


@app.get("/api/me/{student_id}")
def me(student_id: str) -> dict:
    """
    One learner's own misconception profile.

    The student-facing mirror of the teacher view, and the reward layer we
    settled on: repaired bugs do not disappear, they stay visible in teal as a
    record of what you personally unpicked. That is a truer thing to show
    someone than a streak counter, because it is cumulative, earned, and
    survives you taking a week off.
    """
    def enrich(state) -> dict:
        data = state.to_dict()
        try:
            spec = registry.get(state.bug_id)
            data["name"] = spec.name
            data["category"] = spec.display_category
            data["description"] = spec.description
        except KeyError:
            data["name"] = state.bug_id
            data["category"] = ""
            data["description"] = ""
        return data

    live = [enrich(s) for s in _tracer.live_bugs(student_id)]
    repaired = [enrich(s) for s in _tracer.repaired_bugs(student_id)]
    return {
        "student_id": student_id,
        "name": _names.get(student_id, "you"),
        "live_bugs": live,
        "repaired_bugs": repaired,
        "encounters": sum(b["encounters"] for b in live + repaired),
        "is_new": not live and not repaired,
    }
