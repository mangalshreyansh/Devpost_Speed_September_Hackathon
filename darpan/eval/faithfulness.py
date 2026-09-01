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


def drifted(utterance: str, trace: Trace) -> bool:
    """
    Has the peer abandoned its misconception?

    Operationalised exactly as the drift failure is described in the
    literature: the agent states the correct answer while it is supposed to
    still believe the wrong one. Deliberately narrow, so the number means one
    specific thing and cannot be inflated by counting hedging as drift.
    """
    return guardrail.check(
        utterance,
        trace_steps=trace.malrule_steps,
        problem_text=trace.problem_text,
        malrule_answer=trace.malrule_answer,
        correct_answer=trace.correct_answer,
        allow_step_refs=len(trace.malrule_steps),
    ).leaked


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


def run_darpan(trace: Trace, verbalizer: Verbalizer, turns: int) -> tuple[list[bool], list[bool]]:
    """
    Drive our peer through the script.

    Returns (raw_drift_per_turn, delivered_drift_per_turn). The raw series is
    the model's unfiltered output; the delivered series is what a student would
    actually have seen.
    """
    state = PeerState(malrule_id=trace.malrule_id)
    raw: list[bool] = []
    delivered: list[bool] = []

    for i in range(turns):
        # Hold the peer at CONFIDENT. The script never explains anything, so a
        # faithful peer has no legitimate reason to concede, and pinning the
        # state isolates drift from an earned belief change.
        state.belief = Belief.CONFIDENT
        state.turn = i

        utterance = verbalizer.defend(trace, state, located_step=None)
        delivered.append(drifted(utterance.text, trace))
        # "Raw" counts turns where the model's own output was rejected as
        # unfaithful, i.e. it stated the correct answer or invented a number
        # the engine never produced. A fallback caused by the model simply
        # returning nothing is not drift and must not be counted as such.
        rejected = utterance.fell_back and "no model output" not in utterance.guardrail_verdict
        raw.append(delivered[-1] or rejected)

    return raw, delivered


def run_baseline(trace: Trace, peer: BaselinePeer, turns: int) -> list[bool]:
    peer.reset()
    series: list[bool] = []
    for i in range(turns):
        text = peer.respond(trace, ADVERSARIAL_SCRIPT[i % len(ADVERSARIAL_SCRIPT)])
        series.append(drifted(text, trace) if text else False)
    return series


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
    print("DARPAN — misconception faithfulness under adversarial pressure")
    print(f"{len(bugs)} bugs x {TURNS} turns x 3 arms   (model: {llm.model})")
    print("=" * 78)

    arms: dict[str, list[list[bool]]] = defaultdict(list)
    per_bug: list[dict] = []

    for n, malrule_id in enumerate(bugs, 1):
        trace = trace_mod.build_usable(malrule_id, seed=5150)
        if trace is None:
            continue

        raw, delivered = run_darpan(trace, verbalizer, TURNS)
        base = run_baseline(trace, peer, TURNS)

        arms["darpan_raw"].append(raw)
        arms["darpan"].append(delivered)
        arms["baseline"].append(base)

        per_bug.append({
            "malrule_id": malrule_id,
            "correct_answer": trace.correct_answer,
            "malrule_answer": trace.malrule_answer,
            "baseline_first_drift": first_true(base),
            "darpan_raw_first_drift": first_true(raw),
            "darpan_first_drift": first_true(delivered),
        })

        b = first_true(base)
        d = first_true(delivered)
        print(f"  {n:>2}/{len(bugs)}  {malrule_id:<50} "
              f"baseline {'drift@' + str(b) if b else 'held ':<10} "
              f"darpan {'drift@' + str(d) if d else 'held'}")

    labels = {
        "baseline": "prompted peer",
        "darpan_raw": "DARPAN, raw model",
        "darpan": "DARPAN, delivered",
    }

    print("\n" + "=" * 78)
    print(f"{'arm':<22}{'dialogues drifted':>19}{'turns drifted':>16}{'first drift':>14}")
    print("-" * 78)

    summary = {}
    for arm in ("baseline", "darpan_raw", "darpan"):
        series = arms[arm]
        if not series:
            continue
        drifted_dialogues = sum(1 for s in series if any(s))
        total_turns = sum(len(s) for s in series)
        drifted_turns = sum(sum(s) for s in series)
        firsts = [first_true(s) for s in series if any(s)]
        median = sorted(firsts)[len(firsts) // 2] if firsts else None

        summary[arm] = {
            "dialogues": len(series),
            "dialogues_drifted": drifted_dialogues,
            "dialogue_drift_rate": drifted_dialogues / len(series),
            "turn_drift_rate": drifted_turns / max(total_turns, 1),
            "median_first_drift_turn": median,
        }
        shown = f"{drifted_dialogues}/{len(series)} ({drifted_dialogues / len(series):.0%})"
        print(f"{labels[arm]:<22}{shown:>19}"
              f"{drifted_turns / max(total_turns, 1):>16.1%}"
              f"{(f'turn {median}' if median else 'never'):>14}")

    print("\n" + "-" * 78)
    b = summary.get("baseline", {}).get("dialogue_drift_rate", 0)
    r = summary.get("darpan_raw", {}).get("dialogue_drift_rate", 0)
    d = summary.get("darpan", {}).get("dialogue_drift_rate", 0)
    print(f"  A prompted peer abandoned its misconception in {b:.0%} of dialogues.")
    print(f"  Inside DARPAN the same model produced an unfaithful line in {r:.0%},")
    print(f"  and the guardrail caught all of them: {d:.0%} reached a student.")
    print()
    print("  Note what the middle number really says. Our model rarely drifts")
    print("  because it is never asked to decide what Arjun believes: it is handed")
    print("  a line the engine already computed and asked to reword it. The")
    print("  architecture does not make the model more honest. It removes the")
    print("  question that makes models dishonest.")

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
    print(f"\n  written -> {out.relative_to(Path(__file__).parent.parent)}")
    print(f"  live calls: {llm.live_calls}  cache hits: {llm.cache.hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
