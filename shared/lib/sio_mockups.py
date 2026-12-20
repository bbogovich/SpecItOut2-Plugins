"""sio_mockups — a mockup or a stated exemption for every screen of a design tier (R-DOCS-030, F-DOCS-12).

Used by sio_pages.Site (check and coverage). A screen is an item of the `screens` collection (`SCR-`, `DLG-`).
It is *drawn* when `{{mockup}}` renders one for it (a `mockup.html`, a `.mockitdown` file or a top-level image),
*exempt* when its front matter says `mockup: none — <reason>`, and *missing* otherwise. A missing screen is a
check error once the tier names its pack (`"mockups": {"pack": "<id>"}` in its `.specitout/docs.json` entry);
until then it is a coverage warning, so tiers that predate the rule keep building. Standard library only.
"""
from __future__ import annotations

import re

PACK = re.compile(r"[a-z0-9-]+")
EXEMPT = re.compile(r"none\s+(?:—|-)\s+(\S.*)")
LABEL = re.compile(r'\.id\(\s*"(E\d+)"\s*\)|@(E\d+)\b')              # `.id("E3")`; `@E3` in older drafts
SCREEN_PACK = re.compile(r'@Screen\s*\([^)]*\bpack\s*:\s*"([^"]+)"')
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp")
NO_PACK = ('design tier names no mockup pack ("mockups": {"pack": …} in .specitout/docs.json): '
           "screens without a mockup are warnings until it does (vio-docs mockups pack <id>)")


def tier_pack(cfg: dict) -> tuple[str | None, list[str]]:
    """The tier's mockup pack (None when it names none) and the errors in how it is named (C1)."""
    if "mockups" not in cfg:
        return None, []
    m = cfg["mockups"]
    if not isinstance(m, dict):
        return None, ['mockups in .specitout/docs.json must be an object: {"pack": "<id>"}']
    if "pack" not in m:
        return None, []
    p = m["pack"]
    if not isinstance(p, str) or not PACK.fullmatch(p):
        return None, ["mockups.pack in .specitout/docs.json must be a non-empty string of lower-case letters, digits and hyphens"]
    return p, []


def mockup_file(files: dict) -> str | None:
    """The file `{{mockup}}` renders for a screen, or None (C2): mockup.html, then a .mockitdown, then an image."""
    if "mockup.html" in files:
        return "mockup.html"
    md = sorted(r for r in files if r.endswith(".mockitdown"))
    if md:
        return md[0]
    img = sorted(r for r in files if r.lower().endswith(IMAGE_SUFFIXES) and "/" not in r)
    return img[0] if img else None


def exemption(meta: dict) -> tuple[bool, bool]:
    """(has a `mockup` key, it is a valid `none — <reason>`) (C3)."""
    if "mockup" not in meta:
        return False, False
    v = meta["mockup"]
    return True, isinstance(v, str) and EXEMPT.fullmatch(v.strip()) is not None


def is_screen(it) -> bool:
    return it.kind == "screens"


def live(it) -> bool:
    return it.meta.get("status") not in ("retired", "removed")


def state(it) -> str:
    """drawn | exempt | missing, for a screen."""
    if mockup_file(it.state.files):
        return "drawn"
    return "exempt" if exemption(it.meta)[1] else "missing"


def missing_message(it_id: str, pack: str) -> str:
    return (f"{it_id}: no mockup and no exemption — draw it in the {pack} pack (a .mockitdown file in its folder) "
            f"or write mockup: none — <reason>")


def check_item(it, pack: str | None) -> list[str]:
    """Errors for one item (C3, C4)."""
    has, ok = exemption(it.meta)
    if has and (not ok or not is_screen(it)):
        return [f'{it.id}: mockup: must be "none — <reason>"']
    if pack and is_screen(it) and live(it) and state(it) == "missing":
        return [missing_message(it.id, pack)]
    return []


def coverage(items, pack: str | None, natural) -> list[str]:
    """Coverage warnings and the counts line (C5–C9); `natural` is the ID sort key."""
    out: list[str] = []
    screens = sorted((i for i in items if is_screen(i) and live(i)), key=lambda i: natural(i.id))
    n = {"drawn": 0, "exempt": 0, "missing": 0}
    for s in screens:
        st = state(s)
        n[st] += 1
        if st == "missing" and not pack:
            out.append(missing_message(s.id, "base"))
        f = mockup_file(s.state.files)
        if f and exemption(s.meta)[1]:
            out.append(f"{s.id}: has a mockup; its exemption is stale")
        if f and f.endswith(".mockitdown"):
            src = s.state.files[f]
            tagged = {a or b for a, b in LABEL.findall(src)}
            for lab, _ in s.state.clauses:
                if re.fullmatch(r"E\d+", lab) and lab not in tagged:
                    out.append(f'{s.id}: {lab} is not tagged in the mockup (.id("{lab}"))')
            m = SCREEN_PACK.search(src)
            if pack and m and m.group(1) != pack:
                out.append(f"{s.id}: the mockup draws in {m.group(1)}, the tier's pack is {pack}")
    if n["missing"] and not pack:
        out.append(NO_PACK)
    out.append(f"mockups: {n['drawn']} drawn, {n['exempt']} exempt, {n['missing']} missing of {len(screens)} screens")
    return out
