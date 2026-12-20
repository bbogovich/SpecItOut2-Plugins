"""sio_mockitdown_site — the mockitdown extension and fence in the generated site configuration (R-DOCS-032, F-DOCS-12).

A site with a design tier (a page-plan tier with a `screens` collection) renders the mockups of its screens with
mockitdown. `add_mockitdown` adds to the site file's text the Markdown extension `mockitdown` (with the tier's pack)
and the custom fence under `pymdownx.superfences`, editing lines so nothing else in the file changes; a site file
that already mentions `mockitdown` is never touched. `warnings` is what `coverage` says about the site file and
`requirements.txt`. No path of the machine appears in anything generated. Standard library only.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REQUIREMENT = "mockitdown[markdown]>=0.5,<0.6"
FENCE = ["- name: mockitdown",
         "  class: mockitdown",
         "  format: !!python/name:mockitdown.fence.format",
         "  validator: !!python/name:mockitdown.fence.validate"]
SUPERFENCES = re.compile(r"(\s*)-\s+pymdownx\.superfences(\s*:)?\s*(#.*)?")
DEFAULT_PACK = re.compile(r"^\s*default_pack:\s*['\"]?([\w-]+)", re.M)


def mentions(text: str) -> bool:
    return "mockitdown" in text


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _blank(line: str) -> bool:
    return not line.strip() or line.lstrip().startswith("#")


def _block_end(lines: list[str], start: int, key_indent: int, seq_indent: int | None = None) -> int:
    """One past the last content line of the block that follows lines[start] (a `key:` at key_indent): its lines are
    indented deeper than the key, or are `- ` entries at the key's own indent (YAML allows that for a sequence)."""
    end = start + 1
    for k in range(start + 1, len(lines)):
        ln = lines[k]
        if _blank(ln):
            continue
        ind = _indent(ln)
        if ind > key_indent or (ind == key_indent and ln.lstrip().startswith("- ") and seq_indent is not None):
            end = k + 1
        else:
            break
    return end


def add_mockitdown(text: str, pack: str) -> str | None:
    """`text` with the mockitdown extension and fence added, or None when its markdown_extensions are written in a
    shape this does not edit (an inline list, inline superfences options): the caller leaves the file as written."""
    lines = text.split("\n")
    trail = lines[-1] == ""
    if trail:
        lines.pop()
    ext = ["- mockitdown:", f"    default_pack: {pack}"]
    fence_entry = ["- pymdownx.superfences:", "    custom_fences:", *["      " + f for f in FENCE]]
    key = next((i for i, ln in enumerate(lines) if re.fullmatch(r"markdown_extensions\s*:\s*(#.*)?", ln)), None)
    if key is None:
        if any(ln.startswith("markdown_extensions") for ln in lines):
            return None
        out = lines + ([""] if lines and lines[-1].strip() else []) + ["markdown_extensions:"] + \
            ["  " + x for x in [*fence_entry, *ext]]
        return "\n".join(out) + ("\n" if trail else "")
    first = next((k for k in range(key + 1, len(lines)) if not _blank(lines[k])), None)
    if first is None or not lines[first].lstrip().startswith("- "):
        return None
    ind = _indent(lines[first])
    end = _block_end(lines, key, 0, ind)
    pad = " " * ind
    sup = next((k for k in range(first, end) if _indent(lines[k]) == ind and SUPERFENCES.fullmatch(lines[k])), None)
    ins: list[tuple[int, list[str]]] = []                    # (insert before line, new lines), applied last first
    if sup is None:
        ins.append((_last(lines, first, end), [pad + x for x in fence_entry]))
    else:
        m = SUPERFENCES.fullmatch(lines[sup])
        if not m.group(2):                                    # `- pymdownx.superfences`, no options
            lines[sup] = f"{pad}- pymdownx.superfences:"
            ins.append((sup + 1, [pad + x for x in fence_entry[1:]]))
        else:
            sub_end = next((k for k in range(sup + 1, end) if not _blank(lines[k]) and _indent(lines[k]) <= ind), end)
            body = [k for k in range(sup + 1, sub_end) if not _blank(lines[k])]
            if not body:
                ins.append((sup + 1, [pad + x for x in fence_entry[1:]]))
            else:
                kind = _indent(lines[body[0]])
                cf = next((k for k in body if _indent(lines[k]) == kind and re.fullmatch(r"\s*custom_fences\s*:\s*(#.*)?", lines[k])), None)
                if cf is None:
                    if any(lines[k].lstrip().startswith("custom_fences") for k in body):
                        return None                           # custom_fences with an inline value
                    ins.append((_last(lines, sup + 1, sub_end), [" " * kind + "custom_fences:", *[" " * (kind + 2) + f for f in FENCE]]))
                else:
                    items = [k for k in range(cf + 1, sub_end) if not _blank(lines[k])
                             and (_indent(lines[k]) > kind or lines[k].lstrip().startswith("- "))]
                    li = _indent(lines[items[0]]) if items else kind + 2
                    if items and not lines[items[0]].lstrip().startswith("- "):
                        return None
                    ins.append((_last(lines, cf + 1, items[-1] + 1 if items else cf + 1), [" " * li + f for f in FENCE]))
    ins.append((_last(lines, first, end), [pad + x for x in ext]))
    for _, at, new in sorted(((k, *p) for k, p in enumerate(ins)), key=lambda p: (-p[1], -p[0])):   # last position first;
        lines[at:at] = new                                    # at the same one the earlier insertion ends up first
    return "\n".join(lines) + ("\n" if trail else "")


def _last(lines: list[str], lo: int, hi: int) -> int:
    """The line after the last content line in lines[lo:hi] (trailing blank and comment lines stay below)."""
    at = lo
    for k in range(lo, hi):
        if not _blank(lines[k]):
            at = k + 1
    return at


def warnings(root: Path, pack: str | None) -> list[str]:
    """What `coverage` says about a site with a design tier (C2, C4): the site file's `default_pack` against the
    tier's, the shape the generated configuration cannot be added to, and a `requirements.txt` without mockitdown."""
    try:
        proj = json.loads((root / ".specitout" / "docs.json").read_text())
    except (OSError, ValueError):
        return []
    site = root / proj.get("site", "site.yml")
    name = proj.get("site", "site.yml")
    out: list[str] = []
    text = site.read_text() if site.exists() else ""
    if site.exists():
        if mentions(text):
            m = DEFAULT_PACK.search(text[text.index("mockitdown"):])
            if pack and m and m.group(1) != pack:
                out.append(f"{name}: mockitdown default_pack {m.group(1)} differs from the design tier's pack {pack}")
        elif add_mockitdown(text, pack or "base") is None:
            out.append(f"{name}: cannot add the mockitdown extension and fence (markdown_extensions or pymdownx.superfences "
                       f"written inline): add them by hand (policy docs-sites)")
    req = root / Path(proj.get("mkdocs", "mkdocs.yml")).parent / "requirements.txt"
    if req.exists() and not re.search(r"^\s*mockitdown(?![\w-])", req.read_text(), re.M | re.I):
        out.append(f"requirements.txt does not name mockitdown: add the line {REQUIREMENT} (policy docs-sites)")
    return out
