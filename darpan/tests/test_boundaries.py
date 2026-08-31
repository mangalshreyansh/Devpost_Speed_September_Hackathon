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
