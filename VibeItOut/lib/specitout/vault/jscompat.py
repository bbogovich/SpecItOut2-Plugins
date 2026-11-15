"""JavaScript-semantics helpers so the Python `vg` produces byte-identical output.

The output format follows JavaScript semantics (the original implementation's), and
agents, hooks and the Swift app all parse it byte for byte. Several JS behaviours differ from Python's defaults in ways that change bytes:

- Number formatting: JS prints 1.0 as `1`, 1e-7 as `1e-7`, 0.00001 as `0.00001`.
- JSON.stringify omits `undefined` object members (modelled here as `UNDEF`).
- `Math.round` rounds half toward +infinity; Python's `round` is banker's rounding.
- `String.prototype.localeCompare` uses ICU root collation, not code-point order.
- JS regex `\\s`, `\\w`, `.` and `String.trim` use different character sets than Python.

Standard library only.
"""

from __future__ import annotations

import datetime as _dt
import math
import unicodedata
from decimal import Decimal

# ── undefined ────────────────────────────────────────────────────────────────


class _Undefined:
    __slots__ = ()

    def __repr__(self) -> str:
        return "UNDEF"

    def __bool__(self) -> bool:
        return False


UNDEF = _Undefined()

# ── character classes (JS regex semantics) ───────────────────────────────────

_WS_CHARS = "\t\n\v\f\r           " \
            "       　﻿"
S = "[" + _WS_CHARS + "]"           # JS \s
NS = "[^" + _WS_CHARS + "]"         # JS \S
DOT = "[^\n\r  ]"         # JS . (no s flag)
W = "[A-Za-z0-9_]"                  # JS \w (always ASCII)
# JS multiline anchors (m flag): line terminators are \n \r    .
ML_START = "(?:\\A|(?<=[\n\r  ]))"
ML_END = "(?=[\n\r  ]|\\Z)"


def trim(s: str) -> str:
    return s.strip(_WS_CHARS)


def trim_end(s: str) -> str:
    return s.rstrip(_WS_CHARS)


# ── numbers ──────────────────────────────────────────────────────────────────


def js_round(x: float) -> int:
    """Math.round: nearest integer, ties toward +infinity."""
    r = math.floor(x)
    return r + 1 if x - r >= 0.5 else r


def round_to(n, digits: int = 3):
    """`Math.round(Number(n) * 10**d) / 10**d` computed in IEEE doubles, as JS does."""
    f = 10 ** digits
    x = float(n) * f
    if math.isnan(x) or math.isinf(x):
        return x
    return js_round(x) / f


def num_str(x) -> str:
    """ECMAScript Number::toString for a finite number."""
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, int):
        return str(x)
    if math.isnan(x):
        return "NaN"
    if math.isinf(x):
        return "Infinity" if x > 0 else "-Infinity"
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    d = Decimal(repr(abs(x)))
    t = d.as_tuple()
    digits = "".join(str(v) for v in t.digits).rstrip("0") or "0"
    # value = 0.digits * 10**n  →  n = number of integer digits
    n = len(t.digits) + t.exponent
    k = len(digits)
    if k <= n <= 21:
        return sign + digits + "0" * (n - k)
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * (-n) + digits
    e = n - 1
    esign = "+" if e >= 0 else "-"
    mant = digits if k == 1 else digits[0] + "." + digits[1:]
    return f"{sign}{mant}e{esign}{abs(e)}"


_DEC_RE = None


def to_number(v):
    """JS Number(v) for the values the CLI and HTTP layer produce. Integral results are
    returned as int so they bind as SQLite integers; they print identically either way."""
    import re
    global _DEC_RE
    if _DEC_RE is None:
        _DEC_RE = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
    if v is UNDEF:
        return float("nan")
    if v is None:
        return 0
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, list):
        if not v:
            return 0
        return to_number(js_str(v[0])) if len(v) == 1 else float("nan")
    s = trim(str(v))
    if s == "":
        return 0
    if _DEC_RE.fullmatch(s):
        f = float(s)
        return int(f) if f.is_integer() and abs(f) < 2 ** 53 else f
    for prefix, base in (("0x", 16), ("0o", 8), ("0b", 2)):
        if s[:2].lower() == prefix:
            try:
                return int(s[2:], base)
            except ValueError:
                return float("nan")
    if s in ("Infinity", "+Infinity"):
        return float("inf")
    if s == "-Infinity":
        return float("-inf")
    return float("nan")


def is_finite_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


# ── String() / truthiness ────────────────────────────────────────────────────


def js_str(v) -> str:
    if v is UNDEF:
        return "undefined"
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return num_str(v)
    if isinstance(v, list):
        return ",".join("" if x is None or x is UNDEF else js_str(x) for x in v)
    if isinstance(v, dict):
        return "[object Object]"
    return str(v)


def truthy(v) -> bool:
    if v is None or v is UNDEF or v is False:
        return False
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v != 0 and not (isinstance(v, float) and math.isnan(v))
    if isinstance(v, str):
        return v != ""
    return True  # lists and dicts are always truthy in JS


def nullish(v) -> bool:
    return v is None or v is UNDEF


def coalesce(*values):
    """a ?? b ?? c"""
    for v in values[:-1]:
        if not nullish(v):
            return v
    return values[-1]


# ── dates ────────────────────────────────────────────────────────────────────

_EPOCH = _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)


def iso_from_ms(ms: int) -> str:
    """Date.prototype.toISOString for an integer epoch-millisecond value."""
    t = _EPOCH + _dt.timedelta(milliseconds=ms)
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{ms % 1000:03d}Z"


def now_ms() -> int:
    import time
    return time.time_ns() // 1_000_000


def now_iso() -> str:
    return iso_from_ms(now_ms())


def mtime_ms(st) -> int:
    """File mtime in ms: Math.round(sec*1e3 + nsec/1e6). Rounded, not truncated — on a
    2851-note vault truncation gives a different value for about half the notes."""
    sec, nsec = divmod(st.st_mtime_ns, 1_000_000_000)
    return js_round(sec * 1e3 + nsec / 1e6)


def parse_iso_ms(s: str):
    """Date.parse for the ISO strings the indexer writes. None if unparseable."""
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        t = _dt.datetime.fromisoformat(s)
        if t.tzinfo is None:
            t = t.replace(tzinfo=_dt.timezone.utc) if "T" not in s else t.astimezone()
        delta = t - _EPOCH
        return (delta.days * 86_400_000) + delta.seconds * 1000 + delta.microseconds // 1000
    except (ValueError, TypeError):
        return None


def local_date(ms: int | None = None) -> str:
    """The local calendar date, in the machine's local time zone."""
    ms = now_ms() if ms is None else ms
    t = _dt.datetime.fromtimestamp(ms / 1000).astimezone()
    return t.strftime("%Y-%m-%d")


def local_time_hhmm(ms: int | None = None) -> str:
    ms = now_ms() if ms is None else ms
    return _dt.datetime.fromtimestamp(ms / 1000).strftime("%H:%M")


def local_midnight_iso(ms: int | None = None) -> str:
    ms = now_ms() if ms is None else ms
    t = _dt.datetime.fromtimestamp(ms / 1000).astimezone()
    midnight = t.replace(hour=0, minute=0, second=0, microsecond=0)
    return iso_from_ms(int(midnight.timestamp()) * 1000)


# ── localeCompare (ICU root collation, ASCII-exact) ──────────────────────────

# Primary order of printable ASCII as a default JS Intl.Collator sorts it
# (measured, not guessed): punctuation is non-ignorable and sorts before digits,
# digits before letters, letters case-insensitively at the primary level.
_ASCII_ORDER = " _-,;:!?.'\"()[]{}@*/\\&#%`^+<=>|~$0123456789aAbBcCdDeEfFgGhHiIjJkKlLmMnNoOpPqQrRsStTuUvVwWxXyYzZ"
_PRIMARY: dict[str, int] = {}
_rank = 0
for _c in _ASCII_ORDER:
    if _c.isalpha() and _c.isupper():
        _PRIMARY[_c] = _PRIMARY[_c.lower()]
    else:
        _rank += 1
        _PRIMARY[_c] = _rank * 10


def _char_weights(ch: str):
    if ch in _PRIMARY:
        return _PRIMARY[ch], 0, 1 if ch.isupper() else 0
    decomposed = unicodedata.normalize("NFD", ch)
    base = decomposed[0]
    accents = decomposed[1:]
    if base in _PRIMARY:
        return _PRIMARY[base], sum(ord(a) for a in accents), 1 if base.isupper() else 0
    # Non-ASCII without an ASCII base: after all ASCII letters, by code point.
    low = base.lower()
    return 10_000 + ord(low), sum(ord(a) for a in accents), 0 if base == low else 1


def collation_key(s: str):
    ws = [_char_weights(c) for c in s]
    return (tuple(w[0] for w in ws), tuple(w[1] for w in ws), tuple(w[2] for w in ws))


# ── JSON.stringify ───────────────────────────────────────────────────────────


def _is_index_key(k: str) -> bool:
    return k.isdigit() and (k == "0" or not k.startswith("0")) and int(k) < 4294967295


def _ordered_items(d: dict):
    """JS own-property order: integer-like keys ascending, then insertion order."""
    idx = sorted((k for k in d if isinstance(k, str) and _is_index_key(k)), key=int)
    rest = [k for k in d if not (isinstance(k, str) and _is_index_key(k))]
    return [(k, d[k]) for k in idx + rest]


def _enc_str(s: str) -> str:
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif o < 0x20 or 0xD800 <= o <= 0xDFFF:
            out.append(f"\\u{o:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _enc(v, indent: str, level: int):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return "null"
        return num_str(v)
    if isinstance(v, str):
        return _enc_str(v)
    if isinstance(v, (list, tuple)):
        if not v:
            return "[]"
        parts = ["null" if (x is UNDEF or callable(x)) else _enc(x, indent, level + 1) for x in v]
        if not indent:
            return "[" + ",".join(parts) + "]"
        pad = "\n" + indent * (level + 1)
        return "[" + pad + ("," + pad).join(parts) + "\n" + indent * level + "]"
    if isinstance(v, dict):
        parts = []
        for k, x in _ordered_items(v):
            if x is UNDEF or callable(x):
                continue
            key = _enc_str(str(k))
            parts.append(key + (": " if indent else ":") + _enc(x, indent, level + 1))
        if not parts:
            return "{}"
        if not indent:
            return "{" + ",".join(parts) + "}"
        pad = "\n" + indent * (level + 1)
        return "{" + pad + ("," + pad).join(parts) + "\n" + indent * level + "}"
    if isinstance(v, set):
        return "{}"
    return _enc_str(str(v))


def dumps(v, pretty: bool = False) -> str:
    """JSON.stringify(v) or JSON.stringify(v, null, 2)."""
    return _enc(v, "  " if pretty else "", 0)
