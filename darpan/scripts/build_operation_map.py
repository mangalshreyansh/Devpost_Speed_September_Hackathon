"""
Build the operation -> malrules index that drives symbolic candidate selection.

Subtlety that cost us a wrong first result: a MalruleLib generator does NOT emit
a fixed operation. The operation depends on which template the seed happens to
select, so `whole_number_thinking` produces multiplication at one seed and
subtraction at another. Sampling a single seed yields incomplete confusion sets
and silently makes diagnosis miss the true bug.

So: sample many seeds per malrule and take the union. A malrule is a candidate
for every operation it can produce.

Run:  python scripts/build_operation_map.py [--seeds N]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import registry  # noqa: E402

SEEDS = 48
if "--seeds" in sys.argv:
    SEEDS = int(sys.argv[sys.argv.index("--seeds") + 1])

OUT = Path(__file__).resolve().parent.parent / "data" / "operation_map.json"


def main() -> int:
    op_to_rules: dict[str, set[str]] = defaultdict(set)
    rule_to_ops: dict[str, list[str]] = {}
    unstable = 0

    specs = registry.specs()
    for spec in specs:
        try:
            generator, _, _ = registry.instantiate(spec.id)
        except Exception:
            continue

        ops: set[str] = set()
        for i in range(SEEDS):
            try:
                ops.add(getattr(generator.generate(seed=1000 + i * 37), "operation", "?"))
            except Exception:
                continue

        if not ops:
            continue
        if len(ops) > 1:
            unstable += 1
        rule_to_ops[spec.id] = sorted(ops)
        for op in ops:
            op_to_rules[op].add(spec.id)

    index = {op: sorted(rules) for op, rules in sorted(op_to_rules.items())}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(index, indent=1))

    (OUT.parent / "malrule_operations.json").write_text(
        json.dumps(rule_to_ops, indent=1)
    )

    sizes = [len(v) for v in index.values()]
    multi = [op for op, v in index.items() if len(v) > 1]
    pools = [len(ops_for(index, mid)) for mid in rule_to_ops]

    print("=" * 70)
    print(f"operation map — {SEEDS} seeds per malrule")
    print("=" * 70)
    print(f"  malrules indexed            {len(rule_to_ops)}")
    print(f"  distinct operations         {len(index)}")
    print(f"  malrules with >1 operation  {unstable}  <- the bug we just fixed")
    print(f"  operations with >1 malrule  {len(multi)}")
    print(f"  largest confusion set       {max(sizes)}")
    print(f"  mean candidate pool size    {sum(pools) / max(len(pools), 1):.2f}")
    print(f"  malrules with pool size 1   {sum(1 for p in pools if p <= 1)}")
    print(f"\n  written -> {OUT.relative_to(OUT.parent.parent)}")

    print("\n  largest confusion sets:")
    for op, rules in sorted(index.items(), key=lambda x: -len(x[1]))[:8]:
        print(f"    {op:<32} {len(rules)}")
    return 0


def ops_for(index: dict[str, list[str]], malrule_id: str) -> set[str]:
    """Every malrule that shares any operation with this one."""
    peers: set[str] = set()
    for rules in index.values():
        if malrule_id in rules:
            peers.update(rules)
    return peers


if __name__ == "__main__":
    raise SystemExit(main())
