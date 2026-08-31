"""
Registry over the vendored MalruleLib.

MalruleLib ships 100+ executable misconceptions, each as a package exposing a
problem generator, a correct algorithm, and a buggy ("malrule") algorithm. This
module discovers them, normalises their metadata, and hands back typed specs.

Nothing here touches a network or a language model. This is component (2) of the
DARPAN architecture: the deterministic core.
"""

from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

MALRULELIB_ROOT = Path(__file__).parent / "malrulelib"
MALRULES_DIR = MALRULELIB_ROOT / "malrules"


def _ensure_importable() -> None:
    """Put the vendored library on sys.path so `import malrules.x.y` resolves."""
    root = str(MALRULELIB_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)


@dataclass(frozen=True)
class MalruleSpec:
    """One executable misconception."""

    id: str  # "fractions.add_numerators_denominators"
    category: str  # "fractions"
    slug: str  # "add_numerators_denominators"
    name: str  # "Add-Numerators-Add-Denominators"
    description: str  # research-grounded prose, often with citations
    templates: tuple[str, ...] = field(default=())

    @property
    def display_category(self) -> str:
        return self.category.replace("_", " ")


class MalruleLoadError(RuntimeError):
    """A malrule package exists but could not be loaded or instantiated."""


def _class_prefix(slug: str) -> str:
    return "".join(part.capitalize() for part in slug.split("_"))


@lru_cache(maxsize=None)
def _load_module(malrule_id: str):
    _ensure_importable()
    return importlib.import_module(f"malrules.{malrule_id}")


def load_classes(malrule_id: str) -> tuple[type, type, type]:
    """
    Resolve (ProblemGenerator, Malrule, CorrectAlgorithm) classes for a malrule.

    MalruleLib names these by convention, with aliases in some packages, so we
    fall back to structural matching rather than trusting the naming alone.
    """
    module = _load_module(malrule_id)
    prefix = _class_prefix(malrule_id.split(".")[-1])

    generator = getattr(module, f"{prefix}ProblemGenerator", None)
    malrule = getattr(module, f"{prefix}Malrule", None)
    correct = None

    for attr in dir(module):
        obj = getattr(module, attr)
        if not isinstance(obj, type):
            continue
        if correct is None and "Correct" in attr and "Algorithm" in attr:
            correct = obj
        if generator is None and attr.endswith("ProblemGenerator"):
            generator = obj
        if malrule is None and attr.endswith("Malrule"):
            malrule = obj

    missing = [
        label
        for label, cls in (
            ("problem generator", generator),
            ("malrule algorithm", malrule),
            ("correct algorithm", correct),
        )
        if cls is None
    ]
    if missing:
        raise MalruleLoadError(f"{malrule_id}: could not resolve {', '.join(missing)}")

    return generator, malrule, correct


def instantiate(malrule_id: str, level: int = 5) -> tuple[Any, Any, Any]:
    """
    Build live instances. Generators vary in whether they accept `level` and
    `difficulty`, so degrade through the plausible signatures rather than
    assuming one.
    """
    generator_cls, malrule_cls, correct_cls = load_classes(malrule_id)

    _ensure_importable()
    from utils import DifficultyLevel  # noqa: E402  (path set above)

    generator = None
    for attempt in (
        lambda: generator_cls(level=level, difficulty=DifficultyLevel.MEDIUM),
        lambda: generator_cls(level=level),
        lambda: generator_cls(),
    ):
        try:
            generator = attempt()
            break
        except TypeError:
            continue
    if generator is None:
        raise MalruleLoadError(f"{malrule_id}: no usable problem-generator signature")

    return generator, malrule_cls(), correct_cls()


def _safe_meta(instance: Any, method: str, fallback: str) -> str:
    try:
        value = getattr(instance, method)()
        return " ".join(str(value).split()) if value else fallback
    except Exception:
        return fallback


def _templates(generator: Any) -> tuple[str, ...]:
    for attr in ("get_templates", "templates", "get_template_names"):
        try:
            value = getattr(generator, attr)
            value = value() if callable(value) else value
            if value:
                return tuple(str(v) for v in value)
        except Exception:
            continue
    return ()


def discover_ids() -> list[str]:
    """Every malrule package on disk, as dotted ids, sorted."""
    ids: list[str] = []
    for category_dir in sorted(MALRULES_DIR.iterdir()):
        if not category_dir.is_dir() or category_dir.name.startswith(("_", ".")):
            continue
        for malrule_dir in sorted(category_dir.iterdir()):
            if not malrule_dir.is_dir() or malrule_dir.name.startswith(("_", ".")):
                continue
            if (malrule_dir / "__init__.py").exists():
                ids.append(f"{category_dir.name}.{malrule_dir.name}")
    return ids


@lru_cache(maxsize=1)
def load_registry() -> dict[str, MalruleSpec]:
    """
    Build the full registry. Malrules that fail to load are skipped rather than
    fatal — a partial registry is more useful than none, and the smoke test
    reports exactly which ones dropped out.
    """
    registry: dict[str, MalruleSpec] = {}
    for malrule_id in discover_ids():
        category, slug = malrule_id.split(".", 1)
        try:
            generator, malrule, _ = instantiate(malrule_id)
        except Exception:
            continue
        registry[malrule_id] = MalruleSpec(
            id=malrule_id,
            category=category,
            slug=slug,
            name=_safe_meta(malrule, "get_name", slug.replace("_", " ").title()),
            description=_safe_meta(malrule, "get_description", ""),
            templates=_templates(generator),
        )
    return registry


def specs() -> list[MalruleSpec]:
    return list(load_registry().values())


def get(malrule_id: str) -> MalruleSpec:
    try:
        return load_registry()[malrule_id]
    except KeyError as exc:
        raise KeyError(f"unknown malrule: {malrule_id}") from exc


def by_category() -> dict[str, list[MalruleSpec]]:
    grouped: dict[str, list[MalruleSpec]] = {}
    for spec in specs():
        grouped.setdefault(spec.category, []).append(spec)
    return grouped


def siblings(malrule_id: str) -> list[MalruleSpec]:
    """
    Malrules in the same category, excluding this one.

    These are the hard negatives for the diagnosis model: bugs that can produce
    similar-looking wrong answers and are genuinely confusable.
    """
    spec = get(malrule_id)
    return [s for s in by_category().get(spec.category, []) if s.id != malrule_id]
