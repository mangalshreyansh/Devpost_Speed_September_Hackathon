"""
The only module in DARPAN that talks to a language model.

Everything else — the engine, diagnosis, the tracer, the state machine — runs
with no network. Keeping the dependency in one file makes that claim checkable
(see tests/test_boundaries.py) rather than merely asserted.

Three things live here:

  Cache      Because the engine is deterministic, the same trace produces the
             same prompt produces the same line. So a given verbalization is
             generated once, ever, and committed to the repo. This does far more
             for rate limits than key rotation does, and it means the recorded
             demo makes zero live calls.

  Key pool   Gemini enforces quota per *project*, not per key, so rotating keys
             inside one project buys nothing. The pool expects one key per
             project, cools a key down on 429, and backs off.

  Fallback   With no key configured at all, generation returns None and callers
             use their templated line. Development is never blocked on a key,
             and the offline story is real rather than aspirational.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

_ENV = Path(__file__).resolve().parent.parent / ".env"
if _ENV.exists():                      # load keys without requiring a shell export
    try:
        from dotenv import load_dotenv
        load_dotenv(_ENV)
    except ImportError:
        for line in _ENV.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                name, _, value = line.partition("=")
                os.environ.setdefault(name.strip(), value.strip())

CACHE_DIR = Path(__file__).parent / "cache"
# Pinned deliberately, not `-latest`: the faithfulness experiment is a measured
# result, and a model that silently moves under it would invalidate the number.
# Verified available 2026-09-01. gemini-3.7-flash returns 503 under load and
# gemini-3.5-flash costs ~16s/call, which is too slow to sit in a dialogue turn.
DEFAULT_MODEL = "gemini-3.5-flash-lite"   # verbalizer: high volume, low reasoning
SCORING_MODEL = "gemini-3.5-flash-lite"   # scorer: heuristic backstops it anyway
DEEP_MODEL = "gemini-3.5-flash"           # available if scoring quality demands it


# --------------------------------------------------------------------------
# cache
# --------------------------------------------------------------------------

def cache_key(*parts: object) -> str:
    payload = "|".join(str(p) for p in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


class Cache:
    """Content-addressed disk cache. Committed to the repo on purpose."""

    def __init__(self, directory: Path = CACHE_DIR) -> None:
        self.dir = directory
        self.dir.mkdir(parents=True, exist_ok=True)
        self.hits = 0
        self.misses = 0

    def _path(self, key: str) -> Path:
        return self.dir / f"{key}.json"

    def get(self, key: str) -> Optional[str]:
        path = self._path(key)
        if not path.exists():
            self.misses += 1
            return None
        try:
            self.hits += 1
            return json.loads(path.read_text(encoding="utf-8"))["text"]
        except Exception:
            return None

    def put(self, key: str, text: str, meta: Optional[dict] = None) -> None:
        payload = {"text": text, "meta": meta or {}}
        try:
            self._path(key).write_text(
                json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
            )
        except OSError:
            # A read-only container may still use the live model; caching is an
            # optimisation and must never turn a valid inference into a 500.
            return

    @property
    def stats(self) -> dict:
        total = self.hits + self.misses
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": self.hits / total if total else 0.0,
            "entries": len(list(self.dir.glob("*.json"))),
        }


# --------------------------------------------------------------------------
# key pool
# --------------------------------------------------------------------------

@dataclass
class _Key:
    value: str
    cooldown_until: float = 0.0
    calls: int = 0
    errors: int = 0

    @property
    def available(self) -> bool:
        return time.time() >= self.cooldown_until


@dataclass
class KeyPool:
    """
    Round-robin over keys, each of which should belong to a *different* Google
    Cloud project — keys sharing a project share quota and rotating between them
    achieves nothing.

    Reads GEMINI_API_KEYS (comma-separated) or falls back to GEMINI_API_KEY.
    """

    keys: list[_Key] = field(default_factory=list)
    _index: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @classmethod
    def from_env(cls) -> "KeyPool":
        raw = os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY", "")
        keys = [_Key(k.strip()) for k in raw.split(",") if k.strip()]
        return cls(keys=keys)

    @property
    def configured(self) -> bool:
        return bool(self.keys)

    def acquire(self) -> Optional[_Key]:
        with self._lock:
            for _ in range(len(self.keys)):
                key = self.keys[self._index % len(self.keys)]
                self._index += 1
                if key.available:
                    key.calls += 1
                    return key
        return None

    def penalise(self, key: _Key, seconds: float = 60.0) -> None:
        with self._lock:
            key.errors += 1
            key.cooldown_until = time.time() + seconds

    @property
    def stats(self) -> dict:
        return {
            "keys": len(self.keys),
            "calls": sum(k.calls for k in self.keys),
            "errors": sum(k.errors for k in self.keys),
            "cooling": sum(1 for k in self.keys if not k.available),
        }


# --------------------------------------------------------------------------
# client
# --------------------------------------------------------------------------

class LLM:
    """Thin Gemini wrapper: cache first, then a pooled key, then give up quietly."""

    def __init__(self, model: str = DEFAULT_MODEL, cache: Optional[Cache] = None,
                 pool: Optional[KeyPool] = None, max_retries: int = 3) -> None:
        self.model = model
        self.cache = cache or Cache()
        self.pool = pool or KeyPool.from_env()
        self.max_retries = max_retries
        self.live_calls = 0

    @property
    def available(self) -> bool:
        return self.pool.configured

    def generate(self, prompt: str, *, key_parts: tuple, temperature: float = 0.6,
                 max_output_tokens: int = 220, use_cache: bool = True) -> Optional[str]:
        """
        Returns generated text, or None when unavailable.

        `key_parts` identifies the cache entry and must capture everything that
        determines the output — malrule, problem, step, belief state. It is
        deliberately separate from the prompt string so that prompt rewording
        does not silently invalidate a hand-checked cache.
        """
        key = cache_key(self.model, *key_parts)
        if use_cache:
            hit = self.cache.get(key)
            if hit is not None:
                return hit

        if not self.pool.configured:
            return None

        text = self._call(prompt, temperature, max_output_tokens)
        if text is None:
            return None

        self.cache.put(key, text, meta={"model": self.model, "parts": [str(p) for p in key_parts]})
        return text

    def _call(self, prompt: str, temperature: float, max_output_tokens: int) -> Optional[str]:
        try:
            from google import genai
            from google.genai import types
        except ImportError:
            return None

        for attempt in range(self.max_retries):
            key = self.pool.acquire()
            if key is None:
                time.sleep(min(2 ** attempt, 8) + random.random())
                continue
            try:
                client = genai.Client(api_key=key.value)
                response = client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=temperature,
                        max_output_tokens=max_output_tokens,
                    ),
                )
                self.live_calls += 1
                return (response.text or "").strip()
            except Exception as exc:
                message = str(exc).lower()
                if "429" in message or "quota" in message or "resource_exhausted" in message:
                    self.pool.penalise(key, seconds=65.0)
                else:
                    self.pool.penalise(key, seconds=5.0)
                time.sleep(min(2 ** attempt, 8) * random.uniform(0.5, 1.5))

        return None

    @property
    def stats(self) -> dict:
        return {"model": self.model, "live_calls": self.live_calls,
                "cache": self.cache.stats, "pool": self.pool.stats}
