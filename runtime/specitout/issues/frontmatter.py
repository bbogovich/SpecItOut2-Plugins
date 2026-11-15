"""Frontmatter codec for the local issue format (spec: app/formats/local-issue-format.md).

A deliberately small YAML subset — the files are written only by this client, so it
only has to read what it writes, plus the modest variations a hand-migrated file may
contain (quoted scalars, flow and block lists, flow maps, one-level block maps). No YAML library: the
standard library has none, and the subset is small (process/dependencies.md).

Unknown keys are preserved *verbatim*: their raw source lines are carried through a
read/write cycle untouched, so a field added by a newer client survives an older one
even if this parser could not have understood its value.
"""

from __future__ import annotations

import json
import re

_PLAIN_SAFE = re.compile(r"^[A-Za-z0-9_./@+-][A-Za-z0-9_ ./@+:#()-]*$")
# Keys whose value is a list of maps written one field per line, rather than as flow maps.
# The work queue's `entries` is the only one: its layout is fixed by the format page
# (app/formats/local-issue-format.md#work-queue) and is read by hand during a crash.
BLOCK_MAP_LIST_KEYS = ("entries",)
_KEY_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s(.*)|)$")


class FrontmatterError(ValueError):
    pass


# ── parsing ─────────────────────────────────────────────────────────────────

def split(text: str) -> tuple[str, str]:
    """Return (frontmatter source, body). Body has its single leading blank line removed."""
    if not text.startswith("---\n"):
        raise FrontmatterError("missing frontmatter")
    end = text.find("\n---", 3)
    if end == -1:
        raise FrontmatterError("unterminated frontmatter")
    close_end = text.find("\n", end + 1)
    fm = text[4:end + 1]
    body = text[close_end + 1:] if close_end != -1 else ""
    if body.startswith("\n"):
        body = body[1:]
    return fm, body


def parse(fm_source: str) -> tuple[dict, dict[str, str]]:
    """Parse frontmatter into (values, raw) where raw maps key -> its verbatim source lines."""
    values: dict = {}
    raw: dict[str, str] = {}
    lines = fm_source.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        m = _KEY_LINE.match(line)
        if not m:
            raise FrontmatterError(f"unparseable frontmatter line: {line!r}")
        key, inline = m.group(1), (m.group(2) or "").strip()
        block = [line]
        j = i + 1
        while j < len(lines) and (lines[j].startswith((" ", "\t")) or lines[j].strip() == ""):
            if lines[j].strip() == "" and (j + 1 >= len(lines) or not lines[j + 1].startswith((" ", "\t"))):
                break
            block.append(lines[j])
            j += 1
        raw[key] = "\n".join(block)
        try:
            if inline:
                values[key] = parse_value(inline)
            elif len(block) > 1:
                values[key] = _parse_block(block[1:])
            else:
                values[key] = None
        except FrontmatterError:
            values[key] = _Unparsed(raw[key])
        i = j
    return values, raw


class _Unparsed:
    """A value this parser could not interpret; carried through verbatim."""

    def __init__(self, source: str):
        self.source = source

    def __eq__(self, other):
        return isinstance(other, _Unparsed) and other.source == self.source


def _parse_block(lines: list[str]):
    """A block list, or a one-level block map (`key: inline-value` lines).

    A list item is either a scalar/flow value (`- text`) or a block map spread over the
    item's own line and the more-indented lines below it — the layout `queue.md` uses for
    its entries (app/formats/local-issue-format.md#work-queue).
    """
    first = next((ln.strip() for ln in lines if ln.strip()), "")
    if first and not first.startswith("-"):
        # One level only. An empty value is null (sync's `baseline` holds cleared fields),
        # but a line indented deeper than the map's own keys is a nested block this subset
        # does not read, so it is refused rather than misread as a sibling key.
        indent = min(len(ln) - len(ln.lstrip()) for ln in lines if ln.strip())
        out = {}
        for line in lines:
            s = line.strip()
            if not s:
                continue
            m = _KEY_LINE.match(s)
            if not m or len(line) - len(line.lstrip()) != indent:
                raise FrontmatterError(f"unsupported nested block: {line!r}")
            out[m.group(1)] = parse_value(m.group(2) or "")
        return out
    items = []
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if not s.startswith("- ") and s != "-":
            raise FrontmatterError(f"unsupported nested block: {line!r}")
        indent = len(line) - len(line.lstrip())
        head = s[2:].strip() if s != "-" else ""
        # Continuation: lines indented deeper than the `-` belong to this item.
        cont, i = [], i + 1
        while i < len(lines):
            nxt = lines[i]
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                break
            if nxt.strip():
                cont.append(nxt.strip())
            i += 1
        if not cont:
            items.append(parse_value(head) if head else None)
            continue
        entry = {}
        for src in ([head] if head else []) + cont:
            m = _KEY_LINE.match(src)
            if not m:
                raise FrontmatterError(f"unsupported nested block: {src!r}")
            entry[m.group(1)] = parse_value(m.group(2) or "")
        items.append(entry)
    return items


def parse_value(s: str):
    s = s.strip()
    if s in ("", "~", "null", "Null", "NULL"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if s.startswith("["):
        return [parse_value(p) for p in _split_flow(s, "[", "]")]
    if s.startswith("{"):
        out = {}
        for part in _split_flow(s, "{", "}"):
            k, sep, v = part.partition(":")
            if not sep:
                raise FrontmatterError(f"bad flow map entry: {part!r}")
            out[_unquote(k.strip())] = parse_value(v)
        return out
    if s.startswith('"'):
        try:
            return json.loads(s)
        except json.JSONDecodeError as err:
            raise FrontmatterError(f"bad double-quoted scalar: {s!r}") from err
    if s.startswith("'"):
        if not s.endswith("'") or len(s) < 2:
            raise FrontmatterError(f"bad single-quoted scalar: {s!r}")
        return s[1:-1].replace("''", "'")
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def _unquote(s: str) -> str:
    v = parse_value(s)
    return v if isinstance(v, str) else s


def _split_flow(s: str, open_ch: str, close_ch: str) -> list[str]:
    if not s.endswith(close_ch):
        raise FrontmatterError(f"unterminated flow collection: {s!r}")
    inner = s[1:-1]
    parts, depth, cur, quote = [], 0, [], None
    i = 0
    while i < len(inner):
        c = inner[i]
        if quote:
            cur.append(c)
            if c == "\\" and quote == '"' and i + 1 < len(inner):
                cur.append(inner[i + 1])
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "\"'":
            quote = c
            cur.append(c)
        elif c in "[{":
            depth += 1
            cur.append(c)
        elif c in "]}":
            depth -= 1
            cur.append(c)
        elif c == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return [p for p in parts if p != ""]


# ── serialising ─────────────────────────────────────────────────────────────

def scalar(v) -> str:
    if v is None:
        return ""
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    s = str(v)
    if _PLAIN_SAFE.match(s) and not s.endswith(":") and ": " not in s and " #" not in s \
            and s not in ("true", "false", "null", "~") and not re.fullmatch(r"-?\d+", s):
        return s
    return json.dumps(s, ensure_ascii=False)


def _flow(v) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(_flow(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {_flow(x)}" for k, x in v.items()) + "}"
    return scalar(v)


def _block_map_item(d: dict) -> str:
    """One list item written as a block map, the layout queue.md's entries use."""
    if not d:
        return "  - {}"
    out = []
    for i, (k, v) in enumerate(d.items()):
        s = _flow(v)
        out.append(("  - " if i == 0 else "    ") + (f"{k}:" if s == "" else f"{k}: {s}"))
    return "\n".join(out)


def emit_key(key: str, value) -> str:
    """Serialise one known key. Lists of maps and long lists use block style."""
    if isinstance(value, _Unparsed):
        return value.source
    if isinstance(value, list):
        if not value:
            return f"{key}: []"
        if key in BLOCK_MAP_LIST_KEYS and all(isinstance(x, dict) for x in value):
            return key + ":\n" + "\n".join(_block_map_item(x) for x in value)
        if any(isinstance(x, dict) for x in value) or key in ("spec-refs",):
            return key + ":\n" + "\n".join(f"  - {_flow(x)}" for x in value)
        return f"{key}: {_flow(value)}"
    if isinstance(value, dict):
        # Block style, one entry per line — the layout the format page shows for `anchor`.
        if not value:
            return f"{key}: {{}}"
        return key + ":\n" + "\n".join(f"  {k}:" if _flow(x) == "" else f"  {k}: {_flow(x)}"
                                       for k, x in value.items())
    s = scalar(value)
    return f"{key}:" if s == "" else f"{key}: {s}"


def render(order: list[str], values: dict, raw: dict[str, str], body: str) -> str:
    """Known keys in canonical order, then unknown keys verbatim in original order."""
    out = []
    for key in order:
        if key in values:
            out.append(emit_key(key, values[key]))
    for key, source in raw.items():
        if key not in order:
            out.append(source)
    text = "---\n" + "\n".join(out) + "\n---\n"
    if body:
        text += "\n" + body.rstrip("\n") + "\n"
    return text
