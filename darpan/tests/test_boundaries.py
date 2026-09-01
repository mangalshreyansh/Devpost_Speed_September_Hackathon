"""
The architectural claim, enforced.

DARPAN's pitch is that three of five components run with no language model.
That is only true if it stays true, so this test fails the build if any module
outside dialogue/llm.py reaches for a network client.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"dialogue/llm.py"}
FORBIDDEN = re.compile(r"^\s*(?:from|import)\s+(google|openai|anthropic|requests|httpx|urllib)\b", re.M)


def source_files():
    for p in ROOT.rglob("*.py"):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith(("engine/malrulelib/", "tests/")):
            continue
        yield rel, p


def test_only_llm_module_touches_network():
    offenders = []
    for rel, path in source_files():
        if rel in ALLOWED:
            continue
        for m in FORBIDDEN.finditer(path.read_text(encoding="utf-8", errors="ignore")):
            offenders.append(f"{rel}: {m.group(0).strip()}")
    assert not offenders, "network imports outside dialogue/llm.py:\n" + "\n".join(offenders)


def test_engine_and_diagnosis_import_without_network_libs():
    import sys
    sys.path.insert(0, str(ROOT))
    for mod in ("engine", "engine.registry", "engine.trace",
                "diagnosis.executable", "diagnosis.perturb",
                "dialogue.state", "dialogue.guardrail"):
        __import__(mod)
    assert "google.genai" not in sys.modules


def test_hybrid_diagnosis_cannot_invent_a_rule():
    """
    The model in the hypothesis tier is a router, not an author.

    It may only select from the candidate list the symbolic layer produced.
    A selection outside that list must be rejected and the symbolic fallback
    used instead, because a rule the engine cannot execute is a rule Arjun
    cannot faithfully demonstrate.
    """
    import sys
    sys.path.insert(0, str(ROOT))
    from diagnosis.hybrid import HybridDiagnoser
    from diagnosis.executable import Candidate
    from engine import trace as trace_mod

    t = trace_mod.build_usable("fractions.add_numerators_denominators", seed=4242)
    assert t is not None

    real = Candidate(
        malrule_id="fractions.add_numerators_denominators",
        name="real", description="", predicted_answer=t.malrule_answer,
        predicted_steps=t.malrule_steps, answer_match=True,
        step_similarity=0.9, divergence_index=None,
    )

    class Hallucinating:
        model = "stub"
        available = True
        def generate(self, *a, **k):
            return '{"malrule_id": "not.a.real.rule", "learner_summary": "x",'\
                   ' "evidence": "y", "confidence": 0.99}'

    d = HybridDiagnoser()
    d.llm = Hallucinating()
    got = d.infer(t, t.malrule_answer, t.malrule_steps, [real])

    assert got.malrule_id == "fractions.add_numerators_denominators"
    assert got.source == "symbolic_fallback"


def test_traces_shown_to_students_have_a_visible_error():
    """
    A trace where the bug produces the right answer must never reach a learner.

    This regressed once: answers were compared as strings, so "2 x 10^3" and
    "2.0 x 10^3" read as a divergence and a student was handed correct working
    and asked to find the mistake in it.
    """
    import sys
    sys.path.insert(0, str(ROOT))
    from engine import registry, trace as trace_mod

    for spec in registry.specs()[:25]:
        t = trace_mod.build_usable(spec.id, seed=777)
        if t is None:
            continue
        assert not trace_mod.answers_equivalent(t.correct_answer, t.malrule_answer), (
            f"{spec.id}: showed a trace whose 'wrong' answer equals the correct one "
            f"({t.malrule_answer!r} vs {t.correct_answer!r})"
        )
