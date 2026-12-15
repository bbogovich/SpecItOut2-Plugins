"""Query engine, leaf helpers: database opening, option access, integer and JSON coercions, keyword lists.

Imports no sibling query module; the others import it (see query.py for the layout).
"""

from __future__ import annotations

import math
import json

from .db import open_db
from .jscompat import UNDEF, js_str, trim, truthy


# Measured on the 12-question set: 0.6 raised default-depth precision 24.5% -> 28.9% and cut
# output ~13%; depth-1 results are unchanged by it (docs: vault/efficacy in the specification).
HOP_DECAY = 0.6


def with_db(cfg, fn):
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        return fn(db)
    finally:
        db.close()


def _cfg_of(opts):
    cfg = _opt(opts, "_cfg")
    return cfg if isinstance(cfg, dict) else None


def _opt(opts, key):
    v = opts.get(key)
    return None if v is UNDEF else v


def js_slice_end(n, length):
    """The `end` argument of Array.prototype.slice."""
    if isinstance(n, float):
        if math.isnan(n):
            return 0
        if math.isinf(n):
            return length if n > 0 else 0
        n = int(n)
    return max(length + n, 0) if n < 0 else min(n, length)


def sql_int(n):
    return int(n) if isinstance(n, float) and n.is_integer() else n


def safe_json(s, fallback=None):
    try:
        v = json.loads(s)
        return v
    except (TypeError, ValueError):
        return [] if fallback is None else fallback


def _split_paths(value) -> list[str]:
    if not truthy(value):
        return []
    items = value if isinstance(value, list) else [value]
    return [t for e in items for t in (trim(x) for x in js_str(e).split(",")) if t]


def normalise_keywords(value) -> list[str]:
    """`--keyword a --keyword b`, `--keyword a,b`, or a string → lowercase list (ANDed)."""
    if not truthy(value):
        return []
    items = value if isinstance(value, list) else [value]
    out, seen = [], set()
    for entry in items:
        for part in js_str(entry).split(","):
            v = trim(part).lower()
            if not v or v in seen:
                continue
            seen.add(v)
            out.append(v)
    return out
