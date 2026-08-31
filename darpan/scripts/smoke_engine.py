"""
Week-1 verification: every malrule loads, executes, and produces a teachable trace.

Run:  python scripts/smoke_engine.py [--verbose]

A malrule that cannot produce a divergent trace is useless to DARPAN — the
student would be asked to find a mistake that isn't visible. This script tells
us exactly which ones are usable before anything gets built on top of them.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import registry, trace  # noqa: E402

VERBOSE = "--verbose" in sys.argv


def main() -> int:
    discovered = registry.discover_ids()
    loaded = registry.load_registry()

    failed_load = [mid for mid in discovered if mid not in loaded]

    usable: list[trace.Trace] = []
    unusable: list[tuple[str, str]] = []

    for malrule_id in sorted(loaded):
        try:
            t = trace.build_usable(malrule_id, seed=4242)
        except Exception as exc:
            unusable.append((malrule_id, f"{type(exc).__name__}: {exc}"))
            continue
        if t is None:
            unusable.append((malrule_id, "no divergent trace in 12 seeds"))
        else:
            usable.append(t)

    print("=" * 74)
    print("DARPAN engine smoke test")
    print("=" * 74)
    print(f"  discovered on disk    {len(discovered)}")
    print(f"  loaded successfully   {len(loaded)}")
    print(f"  produce usable trace  {len(usable)}")
    print(f"  categories            {len(registry.by_category())}")

    if failed_load:
        print(f"\n  FAILED TO LOAD ({len(failed_load)})")
        for mid in failed_load:
            print(f"    - {mid}")

    if unusable:
        print(f"\n  LOADED BUT UNUSABLE ({len(unusable)})")
        for mid, why in unusable:
            print(f"    - {mid:<52} {why}")

    by_cat: dict[str, int] = defaultdict(int)
    for t in usable:
        by_cat[t.category] += 1
    print(f"\n  usable per category:")
    for cat in sorted(by_cat):
        print(f"    {cat:<26} {by_cat[cat]}")

    if usable:
        print("\n" + "=" * 74)
        print("Sample trace")
        print("=" * 74)
        sample = next((t for t in usable if t.category == "fractions"), usable[0])
        _show(sample)

    if VERBOSE:
        for t in usable:
            print()
            _show(t)

    ok = not failed_load and not unusable
    print("\n" + ("PASS" if ok else f"PARTIAL — {len(usable)}/{len(discovered)} usable"))
    return 0 if usable else 1


def _show(t: trace.Trace) -> None:
    print(f"  {t.malrule_id}  ({t.malrule_name})")
    print(f"  problem: {t.problem_text}")
    print(f"  divergence at step {t.divergence_index}")
    print()
    width = max((len(s) for s in t.correct_steps), default=0)
    width = min(max(width, 18), 40)
    rows = max(len(t.correct_steps), len(t.malrule_steps))
    print(f"    {'CORRECT'.ljust(width)}  |  BUGGY")
    print(f"    {'-' * width}--+--{'-' * width}")
    for i in range(rows):
        c = t.correct_steps[i] if i < len(t.correct_steps) else ""
        m = t.malrule_steps[i] if i < len(t.malrule_steps) else ""
        mark = " <<" if i == t.divergence_index else ""
        print(f"    {c[:width].ljust(width)}  |  {m[:width]}{mark}")
    print(f"\n  answer: {t.correct_answer}   student would write: {t.malrule_answer}")


if __name__ == "__main__":
    raise SystemExit(main())
