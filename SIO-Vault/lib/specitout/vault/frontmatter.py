"""Frontmatter parsing and serialisation.

A focused subset of YAML rather than a dependency: the vault's frontmatter shape is
fixed by the semantics module. Regexes use JS character-class semantics (see
jscompat) so parse results stay stable for every consumer of the index.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

from .jscompat import DOT, ML_END, ML_START, NS, S, UNDEF, js_str, to_number, trim, truthy
from .semantics import normalize_rel, priority_to_weight, rel_weight

FM_RE = re.compile(r"\A---\r?\n([\s\S]*?)\r?\n---[ \t]*\r?\n?([\s\S]*)\Z")
_LINE_SPLIT = re.compile(r"\r?\n")
_KEY_LINE = re.compile(r"\A([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(" + DOT + r"*)\Z")
_BLOCK_ITEM = re.compile(r"\A[ \t]+-[ \t]+")
_TOP_KEY = re.compile(r"\A[A-Za-z_][A-Za-z0-9_-]*:")
_ITEM_START = re.compile(r"\A[ \t]+-[ \t]+(" + DOT + r"*)\Z")
_INLINE_KV = re.compile(r"\A([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(" + DOT + r"*)\Z")
_PROP = re.compile(r"\A[ \t]+([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(" + DOT + r"*)\Z")
_INT_RE = re.compile(r"\A-?[0-9]+\Z")
_FLOAT_RE = re.compile(r"\A-?[0-9]*\.[0-9]+\Z")
_STRIP_WIKI = re.compile(r"\A!?\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]\Z")


def utf16_key(s: str) -> bytes:
    """JS default Array.prototype.sort order (UTF-16 code units)."""
    return s.encode("utf-16-be", "surrogatepass")


def parse_note(raw: str) -> dict:
    m = FM_RE.match(raw)
    if not m:
        return {"frontmatter": {}, "body": raw, "raw": None, "links": []}
    scalars, links = parse_frontmatter_text(m.group(1))
    return {"frontmatter": scalars, "body": m.group(2), "raw": m.group(1), "links": links}


def parse_frontmatter_text(fm_text: str):
    scalars: dict = {}
    links: list = []
    lines = _LINE_SPLIT.split(fm_text)
    i = 0
    while i < len(lines):
        line = lines[i]
        if not trim(line) or trim(line).startswith("#"):
            i += 1
            continue
        kv = _KEY_LINE.match(line)
        if not kv:
            i += 1
            continue
        key = kv.group(1)
        inline_value = trim(kv.group(2))
        if key == "links":
            i = _parse_links_block(lines, i + 1, links)
            continue
        if inline_value == "":
            items = []
            j = i + 1
            while j < len(lines) and _BLOCK_ITEM.match(lines[j]):
                items.append(unquote(trim(_BLOCK_ITEM.sub("", lines[j], count=1))))
                j += 1
            scalars[key] = items if items else ""
            i = j
            continue
        scalars[key] = parse_scalar(inline_value)
        i += 1
    return scalars, links


def _parse_links_block(lines, start, out):
    i = start
    current = None

    def flush():
        nonlocal current
        if current is None or not truthy(current.get("target")):
            current = None
            return
        rel_value = current.get("rel")
        if isinstance(rel_value, list):
            raw_rels = rel_value
        elif rel_value is not None and rel_value != "":
            raw_rels = [rel_value]
        else:
            raw_rels = [None]
        priority_weight = priority_to_weight(current.get("priority"))
        for raw_rel in raw_rels:
            rel, valid, legacy = normalize_rel(raw_rel)
            w = current.get("weight")
            if w is not None and w != "":
                weight = clamp_weight(w)
            elif priority_weight is not None:
                weight = clamp_weight(priority_weight)
            else:
                weight = rel_weight(rel)
            out.append({
                "target": current["target"],
                "rel": rel,
                "relValid": valid,
                "relLegacy": legacy,
                "relRaw": raw_rel,
                "weight": weight,
                "note": current["note"] if current.get("note") is not None else "",
            })
        current = None

    while i < len(lines):
        line = lines[i]
        if not trim(line):
            i += 1
            continue
        if _TOP_KEY.match(line):
            break
        item = _ITEM_START.match(line)
        if item:
            flush()
            current = {}
            rest = trim(item.group(1))
            inline_kv = _INLINE_KV.match(rest)
            if inline_kv:
                current[inline_kv.group(1)] = parse_scalar(trim(inline_kv.group(2)))
            elif rest:
                current["target"] = strip_wikilink(unquote(rest))
            i += 1
            continue
        prop = _PROP.match(line)
        if prop and current is not None:
            current[prop.group(1)] = parse_scalar(trim(prop.group(2)))
        i += 1
    flush()
    return i


def parse_scalar(value: str):
    if value == "":
        return ""
    if value == "[]":
        return []
    if value.startswith("[") and value.endswith("]"):
        return [x for x in (unquote(trim(s)) for s in value[1:-1].split(",")) if x]
    unq = unquote(value)
    if _INT_RE.match(unq):
        n = int(unq)
        return float(n) if abs(n) >= 2 ** 53 else n
    if _FLOAT_RE.match(unq):
        f = float(unq)
        return int(f) if f.is_integer() and abs(f) < 2 ** 53 else f
    if unq == "true":
        return True
    if unq == "false":
        return False
    return unq


def unquote(s) -> str:
    s = js_str(s)
    s = re.sub(r"\A[\"']", "", s)
    s = re.sub(r"[\"']\Z", "", s)
    return trim(s)


def strip_wikilink(s) -> str:
    s = js_str(s)
    m = _STRIP_WIKI.match(s)
    return trim(m.group(1) if m else s)


def clamp_weight(w) -> float:
    n = to_number(w)
    if not isinstance(n, (int, float)) or isinstance(n, bool) or n != n or n in (float("inf"), float("-inf")):
        return 0.3
    return min(1, max(0, n))


# ── body ─────────────────────────────────────────────────────────────────────

_INLINE_CODE = re.compile(r"`[^`\n]+`")
_LINK_RE = re.compile(r"(!?)\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]")
_FENCE = re.compile(r"\A {0,3}(`{3,}|~{3,})")
_LIST_ITEM = re.compile(r"\A {0,3}(?:[-*+]|[0-9]+[.)])" + S)
_LEADING_WS = re.compile(r"\A" + S)
_INDENTED_CODE = re.compile(r"\A {4,}" + NS)


def extract_wikilinks(body: str) -> list[dict]:
    stripped = _INLINE_CODE.sub("", strip_code(body))
    out = []
    for m in _LINK_RE.finditer(stripped):
        target = trim(m.group(2))
        if not target:
            continue
        out.append({"target": target, "alias": trim(m.group(3) or ""), "isEmbed": m.group(1) == "!"})
    return out


def strip_code(body: str) -> str:
    """Blank out code blocks line by line, tracking fence state."""
    lines = body.split("\n")
    out = []
    fence_char = None
    fence_len = 0
    in_list = False
    for line in lines:
        fence = _FENCE.match(line)
        if fence_char:
            out.append("")
            if fence and fence.group(1)[0] == fence_char and len(fence.group(1)) >= fence_len:
                fence_char = None
                fence_len = 0
            continue
        if fence:
            fence_char = fence.group(1)[0]
            fence_len = len(fence.group(1))
            out.append("")
            continue
        if _LIST_ITEM.match(line):
            in_list = True
        elif trim(line) == "":
            pass
        elif not _LEADING_WS.match(line):
            in_list = False
        if not in_list and _INDENTED_CODE.match(line):
            out.append("")
            continue
        out.append(line)
    return "\n".join(out)


def extract_keywords(frontmatter=None) -> list[str]:
    frontmatter = frontmatter or {}
    raw = frontmatter.get("keywords")
    if isinstance(raw, list):
        entries = raw
    elif truthy(raw):
        entries = [raw]
    else:
        entries = []
    out, seen = [], set()
    for entry in entries:
        if isinstance(entry, bool) or not isinstance(entry, (str, int, float)):
            continue
        value = trim(js_str(entry)).lower()
        if not value or value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


_TAG_FENCE_ML = re.compile(ML_START + r"```[\s\S]*?" + ML_START + r"```")
_TAG_FENCE = re.compile(r"```[\s\S]*?```")
_TAG_HEADING = re.compile(ML_START + r"#{1,6}" + S + DOT + "*" + ML_END)
_INLINE_TAG = re.compile(r"(?:\A|" + S[:-1] + r"(])#([A-Za-z][A-Za-z0-9_/-]*)")


def extract_tags(frontmatter: dict, body: str) -> list[str]:
    tags: set[str] = set()
    raw = frontmatter.get("tags")
    fm_tags = raw if isinstance(raw, list) else ([raw] if truthy(raw) else [])
    for t in fm_tags:
        clean = trim(re.sub(r"\A#", "", js_str(t))).lower()
        if clean:
            tags.add(clean)
    stripped = _TAG_FENCE_ML.sub("", body)
    stripped = _TAG_FENCE.sub("", stripped)
    stripped = _INLINE_CODE.sub("", stripped)
    stripped = _TAG_HEADING.sub("", stripped)
    for m in _INLINE_TAG.finditer(stripped):
        tags.add(m.group(1).lower())
    return sorted(tags, key=utf16_key)


# ── serialisation ────────────────────────────────────────────────────────────

KEY_ORDER = ["title", "type", "tags", "keywords", "projects", "project", "status", "confidence", "source",
             "created", "updated", "session", "supersedes", "aliases"]
_SAFE = re.compile(r"\A[A-Za-z0-9_./@+-]+\Z")
_DATE = re.compile(r"\A[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")


def to_fixed_2(x) -> str:
    """Number.prototype.toFixed(2): exact binary value, ties toward the larger n."""
    return str(Decimal(float(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def serialize_frontmatter(fields: dict, links=None) -> str:
    links = links or []
    lines = ["---"]
    seen = set()

    def emit(key, value):
        if value is None or value is UNDEF or (isinstance(value, str) and value == ""):
            return
        if isinstance(value, list):
            if not value:
                return
            lines.append(f"{key}: [{', '.join(quote_if_needed(v) for v in value)}]")
        else:
            lines.append(f"{key}: {quote_if_needed(value)}")

    for key in KEY_ORDER:
        if key in fields:
            emit(key, fields[key])
            seen.add(key)
    for key, value in fields.items():
        if key in seen or key == "links":
            continue
        emit(key, value)

    if links:
        lines.append("links:")
        for link in links:
            lines.append(f"  - target: {quote_if_needed(strip_wikilink(link['target']))}")
            lines.append(f"    rel: {link['rel']}")
            w = link.get("weight")
            lines.append(f"    weight: {to_fixed_2(clamp_weight(rel_weight(link['rel']) if w is None else w))}")
            if truthy(link.get("note")):
                lines.append(f"    note: {quote_if_needed(link['note'])}")
    lines.append("---")
    return "\n".join(lines)


def quote_if_needed(value) -> str:
    s = js_str(value)
    if s == "":
        return '""'
    if _SAFE.match(s):
        return s
    if _DATE.match(s):
        return s
    return '"' + s.replace('"', '\\"') + '"'


def replace_frontmatter(raw: str, new_frontmatter_text: str) -> str:
    m = FM_RE.match(raw)
    if not m:
        return f"{new_frontmatter_text}\n\n{raw}"
    return f"{new_frontmatter_text}\n{m.group(2)}"


_DECLARED_KEYWORD = re.compile(r"(?m)^\|\s*([a-z0-9][a-z0-9._-]*)\s*\|")


def declared_keywords(vault: str) -> set[str]:
    """The keyword vocabulary: the first column of KEYWORDS.md in the vault root."""
    import os
    try:
        with open(os.path.join(vault, "KEYWORDS.md"), encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return set()
    return {k for k in _DECLARED_KEYWORD.findall(text) if k != "keyword"}


def keywords_from_tags(tags, vocabulary) -> list[str]:
    """VP-14: the note's tags that are vocabulary keywords (#swiftui). The index counts them as keywords, so a
    --keyword scope reaches a note that only tags its topic; capture writes them when no --keywords are given."""
    return sorted({t for t in (tags or []) if t in vocabulary})

