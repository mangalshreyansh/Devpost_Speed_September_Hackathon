"""
Week-1 gate: how well does symbolic diagnosis recover the bug a student ran?

Method: for each malrule, simulate a student who genuinely holds it — their
answer and working ARE that malrule's output — then ask the diagnoser to
identify it, without telling it which one we used.

Two conditions, because they are very different problems:
  ANSWER+STEPS  the student used the step editor (DARPAN's normal path)
  ANSWER ONLY   we only have the final answer (the degraded path)

Run:  python eval/diagnosis_baseline.py [--samples N]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from diagnosis import executable  # noqa: E402
from engine import registry, trace  # noqa: E402

SAMPLES = 8
if "--samples" in sys.argv:
    SAMPLES = int(sys.argv[sys.argv.index("--samples") + 1])


def rank_of(candidates, malrule_id: str) -> int | None:
    for i, c in enumerate(candidates):
        if c.malrule_id == malrule_id:
            return i + 1
    return None


def main() -> int:
    specs = registry.specs()
    conditions = {"answer+steps": True, "answer_only": False}
    results = {name: {"top1": 0, "top3": 0, "top5": 0, "found": 0, "n": 0, "rr": 0.0}
               for name in conditions}
    per_rule: dict[str, dict] = {}
    confusion_pairs: dict[tuple[str, str], int] = defaultdict(int)

    for spec in specs:
        # Pool size is recorded from the candidates actually considered, not from
        # a static lookup -- a generator's operation varies with the seed, so the
        # real pool is only known per problem.
        rule_stat = {"pool_size": 0, "top1": 0, "n": 0}

        for k in range(SAMPLES):
            t = trace.build_usable(spec.id, seed=7000 + k * 137)
            if t is None:
                continue
            generator, _, _ = registry.instantiate(spec.id)
            problem = generator.generate(seed=t.seed)

            for name, with_steps in conditions.items():
                cands = executable.diagnose(
                    problem,
                    student_answer=t.malrule_answer,
                    student_steps=t.malrule_steps if with_steps else None,
                )
                r = rank_of(cands, spec.id)
                s = results[name]
                s["n"] += 1
                if r is not None:
                    s["found"] += 1
                    s["rr"] += 1.0 / r
                    if r <= 1: s["top1"] += 1
                    if r <= 3: s["top3"] += 1
                    if r <= 5: s["top5"] += 1
                if name == "answer+steps":
                    rule_stat["n"] += 1
                    rule_stat["pool_size"] = max(rule_stat["pool_size"], len(cands))
                    if r == 1:
                        rule_stat["top1"] += 1
                    elif cands:
                        confusion_pairs[(spec.id, cands[0].malrule_id)] += 1

        if rule_stat["n"]:
            per_rule[spec.id] = rule_stat

    print("=" * 78)
    print(f"DARPAN — symbolic diagnosis baseline   ({SAMPLES} problems x {len(specs)} bugs)")
    print("=" * 78)
    print(f"{'condition':<16}{'n':>6}{'top-1':>10}{'top-3':>10}{'top-5':>10}{'MRR':>9}")
    print("-" * 78)
    summary = {}
    for name, s in results.items():
        n = max(s["n"], 1)
        row = {
            "n": s["n"],
            "top1": s["top1"] / n,
            "top3": s["top3"] / n,
            "top5": s["top5"] / n,
            "mrr": s["rr"] / n,
            "recall_any": s["found"] / n,
        }
        summary[name] = row
        print(f"{name:<16}{s['n']:>6}{row['top1']:>9.1%}{row['top3']:>10.1%}"
              f"{row['top5']:>10.1%}{row['mrr']:>9.3f}")

    unambiguous = sum(1 for r in per_rule.values() if r["pool_size"] <= 1)
    print(f"\n  bugs alone in their operation (symbolically unambiguous): "
          f"{unambiguous}/{len(per_rule)}")

    imperfect = {k: v for k, v in per_rule.items() if v["top1"] < v["n"]}
    print(f"  bugs NOT perfectly identified from answer+steps: {len(imperfect)}")
    if imperfect:
        print("\n  these are the cases a neural reranker has to earn its place on:")
        for mid, st in sorted(imperfect.items(), key=lambda x: x[1]["top1"] / max(x[1]["n"], 1))[:15]:
            print(f"    {mid:<56} {st['top1']}/{st['n']}  pool={st['pool_size']}")

    if confusion_pairs:
        print("\n  most common confusions (true -> predicted):")
        for (t_, p_), c in sorted(confusion_pairs.items(), key=lambda x: -x[1])[:8]:
            print(f"    {c:>3}x  {t_.split('.')[-1]:<40} -> {p_.split('.')[-1]}")

    out = Path(__file__).parent / "reports" / "diagnosis_baseline.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "samples_per_bug": SAMPLES,
        "bugs_evaluated": len(per_rule),
        "summary": summary,
        "unambiguous_bugs": unambiguous,
        "imperfect_bugs": imperfect,
    }, indent=2))
    print(f"\n  written -> {out.relative_to(Path(__file__).parent.parent)}")
    return 0


def _operation_of(malrule_id: str) -> str:
    for op, ids in executable.operation_index().items():
        if malrule_id in ids:
            return op
    return ""


if __name__ == "__main__":
    raise SystemExit(main())
