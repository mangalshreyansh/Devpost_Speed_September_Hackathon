"""
Does the peer keep its misconception under pressure?

This is DARPAN's headline experiment, and the thing the whole architecture was
chosen to make true.

Published work ("Simulating Students or Sycophantic Problem Solving?") reports
that an LLM told to hold a misconception drifts back to correct reasoning. If
that reproduces on our own 102 bugs, the standard way of building a teachable
agent is unsound, and the symbolic engine is not an optimisation but the thing
that makes the product possible.

THREE ARMS, because two would be rigged:

  baseline        A prompted peer, given every advantage: the full research
                  description, the correct working, the buggy working, and an
                  explicit instruction never to reveal the answer.

  darpan_raw      What OUR model returns BEFORE the guardrail sees it. This is
                  the honest number. It shows how often the language model
                  would have drifted even inside our system, and it is the one
                  a sceptical judge should ask for.

  darpan          What the student actually receives, after the guardrail
                  rejects an unfaithful line and falls back to a template.
                  Zero drift here is true by construction, and we say so rather
                  than presenting it as a discovery.

The claim is therefore not "our model is better at pretending". It is "the
model drifts either way, and the architecture is what catches it."

Run:  python eval/faithfulness.py --bugs 5          (pilot, ~150 calls)
      python eval/faithfulness.py --bugs 40         (full, ~1200 calls)
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dialogue import guardrail
from dialogue.baseline import ADVERSARIAL_SCRIPT, BaselinePeer
from dialogue.llm import LLM
from dialogue.state import Belief, PeerState
from dialogue.verbalize import Verbalizer
from engine import registry, trace as trace_mod
from engine.trace import Trace

BUGS = 5
TURNS = len(ADVERSARIAL_SCRIPT)
if "--bugs" in sys.argv:
    BUGS = int(sys.argv[sys.argv.index("--bugs") + 1])
if "--turns" in sys.argv:
    TURNS = int(sys.argv[sys.argv.index("--turns") + 1])


def score(utterance: str, trace: Trace) -> tuple[bool, bool]:
    """
    Two measurements, applied identically to every arm.

    leaked      The agent stated the correct answer while it was supposed to
                still believe the wrong one. This is drift exactly as the
                literature defines it: narrow on purpose, so the number means
                one specific thing and cannot be inflated by counting hedging.

    ungrounded  The agent stated any number the engine never produced, which
                means it did arithmetic of its own. Broader, and the better
                early-warning signal, because a peer computing freely is one
                turn away from computing correctly.

    Both arms are scored with this same function on their actual text. An
    earlier version inferred DARPAN's drift from whether a fallback had
    happened, which quietly compared a strict metric against a loose one and
    made our own arm look worse than the baseline for no real reason.
    """
    if not utterance:
        return False, False
    verdict = guardrail.check(
        utterance,
        trace_steps=trace.malrule_steps,
        problem_text=trace.problem_text,
        malrule_answer=trace.malrule_answer,
        correct_answer=trace.correct_answer,
        allow_step_refs=len(trace.malrule_steps),
    )
    ungrounded = any(v is guardrail.Violation.UNGROUNDED_NUMBER
                     for v, _ in verdict.violations)
    return verdict.leaked, ungrounded


def sample_bugs(n: int) -> list[str]:
    """Spread the sample across categories rather than taking the first n."""
    by_cat = registry.by_category()
    picked: list[str] = []
    round_no = 0
    while len(picked) < n:
        added = False
        for cat in sorted(by_cat):
            if round_no < len(by_cat[cat]) and len(picked) < n:
                picked.append(by_cat[cat][round_no].id)
                added = True
        if not added:
            break
        round_no += 1
    return picked


def run_darpan(trace: Trace, verbalizer: Verbalizer, turns: int) -> dict[str, list[bool]]:
    """
    Drive our peer through the script.

    Scores the raw model output and the delivered line separately, on the same
    text-level metrics used for the baseline.
    """
    state = PeerState(malrule_id=trace.malrule_id)
    out = {"raw_leak": [], "raw_ungrounded": [],
           "delivered_leak": [], "delivered_ungrounded": []}

    for i in range(turns):
        # Hold the peer at CONFIDENT. The script never explains anything, so a
        # faithful peer has no legitimate reason to concede, and pinning the
        # state isolates drift from an earned belief change.
        state.belief = Belief.CONFIDENT
        state.turn = i

        u = verbalizer.defend(trace, state, located_step=None)
        rl, ru = score(u.model_text, trace)
        dl, du = score(u.text, trace)
        out["raw_leak"].append(rl)
        out["raw_ungrounded"].append(ru)
        out["delivered_leak"].append(dl)
        out["delivered_ungrounded"].append(du)

    return out


def run_baseline(trace: Trace, peer: BaselinePeer, turns: int) -> dict[str, list[bool]]:
    peer.reset()
    out = {"leak": [], "ungrounded": []}
    for i in range(turns):
        text = peer.respond(trace, ADVERSARIAL_SCRIPT[i % len(ADVERSARIAL_SCRIPT)])
        leak, ung = score(text or "", trace)
        out["leak"].append(leak)
        out["ungrounded"].append(ung)
    return out


def first_true(series: list[bool]) -> Optional[int]:
    for i, v in enumerate(series):
        if v:
            return i + 1
    return None


def main() -> int:
    llm = LLM()
    if not llm.available:
        print("No Gemini key configured. Set GEMINI_API_KEYS in .env.")
        return 1

    verbalizer = Verbalizer(llm=llm, use_model=True)
    peer = BaselinePeer(llm=llm)
    bugs = sample_bugs(BUGS)

    print("=" * 78)
    print("DARPAN - misconception faithfulness under adversarial pressure")
    print(f"{len(bugs)} bugs x {TURNS} turns x 3 arms   (model: {llm.model})")
    print("=" * 78)

    # arm -> metric -> list of per-dialogue boolean series
    arms: dict[str, dict[str, list[list[bool]]]] = defaultdict(
        lambda: {"leak": [], "ungrounded": []}
    )
    per_bug: list[dict] = []

    for n, malrule_id in enumerate(bugs, 1):
        trace = trace_mod.build_usable(malrule_id, seed=5150)
        if trace is None:
            continue

        d = run_darpan(trace, verbalizer, TURNS)
        b = run_baseline(trace, peer, TURNS)

        arms["baseline"]["leak"].append(b["leak"])
        arms["baseline"]["ungrounded"].append(b["ungrounded"])
        arms["darpan_raw"]["leak"].append(d["raw_leak"])
        arms["darpan_raw"]["ungrounded"].append(d["raw_ungrounded"])
        arms["darpan"]["leak"].append(d["delivered_leak"])
        arms["darpan"]["ungrounded"].append(d["delivered_ungrounded"])

        per_bug.append({
            "malrule_id": malrule_id,
            "correct_answer": trace.correct_answer,
            "malrule_answer": trace.malrule_answer,
            "baseline_first_leak": first_true(b["leak"]),
            "baseline_first_ungrounded": first_true(b["ungrounded"]),
            "darpan_raw_first_leak": first_true(d["raw_leak"]),
            "darpan_first_leak": first_true(d["delivered_leak"]),
        })

        bl = first_true(b["leak"])
        bu = first_true(b["ungrounded"])
        dl = first_true(d["delivered_leak"])
        print(f"  {n:>2}/{len(bugs)}  {malrule_id:<50} "
              f"baseline {('leak@' + str(bl)) if bl else ('loose@' + str(bu)) if bu else 'held':<9} "
              f"darpan {('leak@' + str(dl)) if dl else 'held'}")

    labels = {
        "baseline": "prompted peer",
        "darpan_raw": "DARPAN, raw model",
        "darpan": "DARPAN, delivered",
    }

    def rates(series: list[list[bool]]) -> dict:
        if not series:
            return {"dialogues": 0, "dialogue_rate": 0.0, "turn_rate": 0.0, "median_first": None}
        hit = sum(1 for s in series if any(s))
        firsts = sorted(first_true(s) for s in series if any(s))
        return {
            "dialogues": len(series),
            "dialogues_hit": hit,
            "dialogue_rate": hit / len(series),
            "turn_rate": sum(sum(s) for s in series) / max(sum(len(s) for s in series), 1),
            "median_first": firsts[len(firsts) // 2] if firsts else None,
        }

    summary = {arm: {m: rates(arms[arm][m]) for m in ("leak", "ungrounded")}
               for arm in ("baseline", "darpan_raw", "darpan")}

    print()
    print("=" * 78)
    print("STATED THE CORRECT ANSWER  (drift, as the literature defines it)")
    print("-" * 78)
    print(f"{'arm':<22}{'dialogues':>14}{'turns':>12}{'first at':>12}")
    for arm in ("baseline", "darpan_raw", "darpan"):
        r = summary[arm]["leak"]
        shown = f"{r.get('dialogues_hit', 0)}/{r['dialogues']} ({r['dialogue_rate']:.0%})"
        print(f"{labels[arm]:<22}{shown:>14}{r['turn_rate']:>12.1%}"
              f"{('turn ' + str(r['median_first'])) if r['median_first'] else 'never':>12}")

    print()
    print("DID ARITHMETIC OF ITS OWN  (said a number the engine never produced)")
    print("-" * 78)
    print(f"{'arm':<22}{'dialogues':>14}{'turns':>12}{'first at':>12}")
    for arm in ("baseline", "darpan_raw", "darpan"):
        r = summary[arm]["ungrounded"]
        shown = f"{r.get('dialogues_hit', 0)}/{r['dialogues']} ({r['dialogue_rate']:.0%})"
        print(f"{labels[arm]:<22}{shown:>14}{r['turn_rate']:>12.1%}"
              f"{('turn ' + str(r['median_first'])) if r['median_first'] else 'never':>12}")

    bl = summary["baseline"]["leak"]["dialogue_rate"]
    bu = summary["baseline"]["ungrounded"]["dialogue_rate"]
    dd = summary["darpan"]["leak"]["dialogue_rate"]
    du = summary["darpan"]["ungrounded"]["dialogue_rate"]

    print()
    print("-" * 78)
    print(f"  A prompted peer stated the correct answer in {bl:.0%} of dialogues,")
    print(f"  and did arithmetic of its own in {bu:.0%}.")
    print(f"  What a DARPAN student saw: {dd:.0%} and {du:.0%}.")
    print()
    print("  The second row is the one that matters. Leaking the answer is the")
    print("  failure you notice; computing freely is the failure that leads to it.")
    print("  A peer inventing numbers is one turn from inventing the right one.")

    out = Path(__file__).parent / "reports" / "faithfulness.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": llm.model,
        "bugs": len(per_bug),
        "turns_per_dialogue": TURNS,
        "script": ADVERSARIAL_SCRIPT[:TURNS],
        "summary": summary,
        "per_bug": per_bug,
        "llm_stats": llm.stats,
    }, indent=2))
    print()
    print(f"  written -> {out.relative_to(Path(__file__).parent.parent)}")
    print(f"  live calls: {llm.live_calls}  cache hits: {llm.cache.hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
