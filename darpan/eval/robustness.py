"""
Where does exact symbolic diagnosis break, and does ML have a job here?

The symbolic diagnoser is near-perfect on clean traces. That is not a result
worth reporting on its own, because students do not produce clean traces. This
harness degrades the input the way real student work is degraded and measures
the fall-off.

The output decides a real architectural question: if symbolic matching holds up
under realistic noise, training a neural reranker would be decoration. If it
collapses, the reranker has an evidence-backed job.

Run:  python eval/robustness.py [--samples N]
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from diagnosis import executable, perturb  # noqa: E402
from engine import registry, trace  # noqa: E402

SAMPLES = 6
if "--samples" in sys.argv:
    SAMPLES = int(sys.argv[sys.argv.index("--samples") + 1])

CONDITIONS = [
    ("clean", []),
    ("drop_steps", ["drop_steps"]),
    ("reorder_steps", ["reorder_steps"]),
    ("truncate", ["truncate"]),
    ("slip_in_step", ["slip_in_step"]),
    ("slip_in_answer", ["slip_in_answer"]),
    ("answer_only", ["answer_only"]),
    ("slip+drop", ["slip_in_answer", "drop_steps"]),
    ("realistic_mix", None),
]


def rank_of(candidates, malrule_id: str) -> int | None:
    for i, c in enumerate(candidates):
        if c.malrule_id == malrule_id:
            return i + 1
    return None


def main() -> int:
    specs = registry.specs()
    stats = {name: {"top1": 0, "top3": 0, "found": 0, "n": 0, "rr": 0.0}
             for name, _ in CONDITIONS}

    for spec in specs:
        for k in range(SAMPLES):
            t = trace.build_usable(spec.id, seed=31000 + k * 211)
            if t is None:
                continue
            generator, _, _ = registry.instantiate(spec.id)
            problem = generator.generate(seed=t.seed)
            base = perturb.clean(t.malrule_answer, t.malrule_steps)

            for name, ops in CONDITIONS:
                work = (perturb.realistic(base, seed=k) if ops is None
                        else perturb.apply(base, ops, seed=k))
                cands = executable.diagnose(
                    problem,
                    student_answer=work.answer,
                    student_steps=work.steps or None,
                )
                r = rank_of(cands, spec.id)
                s = stats[name]
                s["n"] += 1
                if r is not None:
                    s["found"] += 1
                    s["rr"] += 1.0 / r
                    if r <= 1: s["top1"] += 1
                    if r <= 3: s["top3"] += 1

    print("=" * 78)
    print(f"DARPAN — diagnosis robustness under realistic student noise")
    print(f"({SAMPLES} problems x {len(specs)} bugs = {SAMPLES * len(specs)} per condition)")
    print("=" * 78)
    print(f"{'condition':<18}{'top-1':>10}{'top-3':>10}{'MRR':>9}   {'drop vs clean':>14}")
    print("-" * 78)

    summary = {}
    clean_top1 = stats["clean"]["top1"] / max(stats["clean"]["n"], 1)
    for name, _ in CONDITIONS:
        s = stats[name]
        n = max(s["n"], 1)
        row = {"top1": s["top1"] / n, "top3": s["top3"] / n,
               "mrr": s["rr"] / n, "n": s["n"]}
        summary[name] = row
        delta = row["top1"] - clean_top1
        flag = "" if name == "clean" else f"{delta:+.1%}"
        print(f"{name:<18}{row['top1']:>9.1%}{row['top3']:>10.1%}{row['mrr']:>9.3f}   {flag:>14}")

    worst = min((v["top1"] for k, v in summary.items() if k != "clean"), default=0)
    print("\n" + "-" * 78)
    print(f"  clean top-1              {clean_top1:.1%}")
    print(f"  worst degraded top-1     {worst:.1%}")
    print(f"  absolute fall-off        {clean_top1 - worst:.1%}")
    print()
    if clean_top1 - worst > 0.15:
        print("  VERDICT: symbolic matching degrades materially under realistic noise.")
        print("           A learned reranker has an evidence-backed job: recover the")
        print("           bug when the answer no longer matches exactly.")
    else:
        print("  VERDICT: symbolic matching is robust. Training a reranker to do the")
        print("           same job would be decoration, not engineering.")

    out = Path(__file__).parent / "reports" / "robustness.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "samples_per_bug": SAMPLES,
        "bugs": len(specs),
        "conditions": summary,
        "clean_top1": clean_top1,
        "worst_top1": worst,
    }, indent=2))
    print(f"\n  written -> {out.relative_to(Path(__file__).parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
