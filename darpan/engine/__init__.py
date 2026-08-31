"""DARPAN engine: deterministic misconception execution. No network, no LLM."""

from .registry import MalruleSpec, specs, get, by_category, siblings, discover_ids
from .trace import Trace, build, build_usable, transfer, divergence_index

__all__ = [
    "MalruleSpec", "specs", "get", "by_category", "siblings", "discover_ids",
    "Trace", "build", "build_usable", "transfer", "divergence_index",
]
