"""sio_tiers — tiers of the SpecItOut documents tool: project and tier loading, upstream tiers and pins,
item loading, replay of change records (state_at, never_released) and change sets. Split out of sio_docs.py.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from sio_items import CR_FILE, Item, State, parse_bundle, parse_fm, read_state, tracking
from sio_changes import ApplyError, apply_cr


# ---------------------------------------------------------------------------
# Project and tier
# ---------------------------------------------------------------------------

def vkey(v: str) -> tuple:
    if not v or v == "pending":
        return (10**9,)
    return tuple(int(x) for x in v.split("."))


@dataclass
class Tier:
    root: Path            # project root
    name: str
    src: Path             # tier source folder (spec/ or definition/)
    docs: Path            # generated MkDocs docs/ (or a subfolder of it)
    docs_prefix: str      # path of this tier inside docs/ ("" for the whole site)
    cfg: dict
    items: dict[str, Item] = field(default_factory=dict)
    alias: str = ""       # an upstream tier's qualifier (`Calendar` in `Calendar:F-3`): a shared design's definitions

    @property
    def collections(self) -> dict:
        return self.cfg["collections"]


def load_project(root: Path) -> dict:
    return json.loads((root / ".specitout/docs.json").read_text())


def load_tier(root: Path, name: str | None) -> Tier:
    proj = load_project(root)
    tiers = proj["tiers"]
    if name is None:
        name = next(iter(tiers))
    cfg = tiers[name]
    docs = root / proj.get("docs", "docs") / cfg.get("docs_prefix", "")
    t = Tier(root, name, root / cfg["source"], docs, cfg.get("docs_prefix", ""), cfg)
    load_items(t)
    return t


# ---------------------------------------------------------------------------
# Upstream tiers and pins (P79 phase 2). A tier's `upstream` lists the tiers it cites: a name for a tier of
# the same project (read in place), or {"tier": name, "repository": path} for one in another repository.
# Each item records, as derived `pins`, the version of every upstream tier when it last changed; an upstream
# item changed after that pin makes the citation suspect.
# ---------------------------------------------------------------------------

SCOPED = re.compile(r"^(\S+?)\s*\(([^)]*)\)\s*$")


def split_ref(ref) -> tuple[str, str | None, list[str]]:
    """`F-13 (E5 I3)` → ("F-13", None, ["E5", "I3"]); `F-12.AC3` → ("F-12", "AC3", []). The parts are the
    citing item's own clauses that the cited item bears on (a design item serving several features)."""
    r, parts = str(ref).strip(), []
    m = SCOPED.match(r)
    if m:
        r, parts = m.group(1), m.group(2).replace(",", " ").split()
    base, _, clause = r.partition(".")
    return base, clause or None, parts


def upstream_tiers(t: Tier) -> list[Tier]:
    """The tiers `t` cites, loaded: in place, or from the repository named (skipped when it is not there)."""
    out = []
    names = load_project(t.root)["tiers"]
    for u in t.cfg.get("upstream") or []:
        if isinstance(u, str):
            if u in names and u != t.name:
                out.append(load_tier(t.root, u))
            continue
        repo = (t.root / u.get("repository", ".")).resolve()
        if not (repo / ".specitout" / "docs.json").exists():
            continue
        want = "spec" if u.get("tier") == "specification" else u.get("tier")
        there = load_project(repo)["tiers"]
        if want in there:
            ut = load_tier(repo, want)
            ut.alias = u.get("name") or ""
            out.append(ut)
    return out


def upstream_index(ups: list[Tier]) -> tuple[dict, dict]:
    """(canonical, accepted): upstream items by the key a citation uses. An item is cited qualified
    (`Calendar:F-3`) when two upstream tiers of the same kind could both have its ID, else bare; a qualified
    citation is always accepted when its tier has a name."""
    canon, accept = {}, {}
    kinds = [u.name for u in ups]
    for u in ups:
        multi = kinds.count(u.name) > 1
        for i, it in u.items.items():
            key = f"{u.alias}:{i}" if multi and u.alias else i
            canon[key] = (u, it)
            accept[key] = (u, it)
            if u.alias:
                accept.setdefault(f"{u.alias}:{i}", (u, it))
        for old, it in alias_index(u.items).items():    # a renamed item is still found by its former ID
            accept.setdefault(old, (u, it))
            if u.alias:
                accept.setdefault(f"{u.alias}:{old}", (u, it))
    return canon, accept


def tier_version(t: Tier) -> str:
    v = t.src / "VERSION"
    return v.read_text().strip() if v.exists() else "0.0.0"


def current_pins(t: Tier, ups: list[Tier] | None = None) -> list[str]:
    return [f"{u.name}@{tier_version(u)}" for u in (upstream_tiers(t) if ups is None else ups)]


def pins_of(it: "Item") -> dict[str, str]:
    return dict(str(p).split("@", 1) for p in it.meta.get("pins") or [] if "@" in str(p))


def read_areas(t: Tier) -> list[str]:
    """The area codes `areas.md` lists in reading order (`| Code | Slug | Title | ...` rows); [] without one."""
    p = t.src / "areas.md"
    out = []
    for ln in (p.read_text().split("\n") if p.exists() else []):
        cells = [c.strip() for c in ln.strip().strip("|").split("|")] if ln.startswith("|") else []
        if len(cells) >= 2 and not set(cells[0]) <= set("-: ") and cells[0] != "Code":
            out.append(cells[0])
    return out


def area_of(item_id: str) -> str | None:
    """`F-REPO-12` → REPO, `UC-DEF-05` → DEF; None for an ID with no area code (`F-12`)."""
    parts = item_id.split("-")
    return parts[1] if len(parts) == 3 and parts[1].isupper() else None


def alias_index(items: dict) -> dict:
    """former ID → item, from each item's `aliases` (IDs it had before `sio-docs rename`)."""
    return {str(a): it for it in items.values() for a in it.meta.get("aliases") or []}


def load_items(t: Tier) -> None:
    primaries = {c["file"]: k for k, c in t.collections.items()}
    pattern = re.compile(t.cfg.get("id_pattern", r"^[A-Z]+(-[A-Z0-9]+)*-\d+[a-z]?$"))
    found: list[tuple[Path, str]] = []
    for prim, kind in primaries.items():
        for p in t.src.rglob(prim):
            if ".draft" in p.parts:
                continue
            if pattern.match(p.parent.name):
                found.append((p.parent, kind))
    dirs = {d for d, _ in found}
    for folder, kind in found:
        prim = t.collections[kind]["file"]
        st = read_state(folder, prim, dirs, *tracking(t.cfg))
        it = Item(folder.name, kind, folder, prim, st)
        for p in folder.iterdir():
            m = CR_FILE.match(p.name)
            if m:
                it.crs.append((int(m.group(1)), parse_fm(p.read_text())[0], p.read_text()))
        it.crs.sort(key=lambda x: x[0])
        if it.id in t.items:
            raise SystemExit(f"duplicate item id {it.id}: {t.items[it.id].folder} and {folder}")
        t.items[it.id] = it


def item_dirs(t: Tier) -> set[Path]:
    return {it.folder for it in t.items.values()}


def find_item(root: Path, item_id: str) -> tuple[Tier, Item]:
    for name in load_project(root)["tiers"]:
        t = load_tier(root, name)
        if item_id in t.items:
            return t, t.items[item_id]
    raise SystemExit(f"no item {item_id}")


def replay(it: Item) -> State:
    base_p = it.folder / "base.md"
    if not base_p.exists():
        if it.crs:
            raise ApplyError(f"{it.id}: change records exist but base.md is missing")
        return it.state
    st = parse_bundle(base_p.read_text())
    for _, _, text in it.crs:
        st = apply_cr(st, text)
    return st


# ---------------------------------------------------------------------------
# Change sets (one file per version, the source of the global change history)
# ---------------------------------------------------------------------------

def load_changesets(t: Tier) -> dict[str, dict]:
    out = {}
    d = t.src / "changes"
    if d.exists():
        for p in d.glob("*.md"):
            meta, body = parse_fm(p.read_text())
            meta["summary"] = body.strip()
            out[meta["version"]] = meta
    return out


def version_date(t: Tier, v: str, sets: dict) -> str:
    return sets.get(v, {}).get("date", "")


def never_released(it: Item) -> bool:
    """The item's history starts before its first release: base.md is a snapshot of the pending item."""
    base_p = it.folder / "base.md"
    return base_p.exists() and parse_bundle(base_p.read_text()).meta.get("version") == "pending"


def state_at(it: Item, v: str) -> State | None:
    """The item as it stood at spec version v, or None if it did not exist yet."""
    base_p = it.folder / "base.md"
    st = parse_bundle(base_p.read_text()) if base_p.exists() else it.state
    if vkey(st.meta.get("version") or "0.0.0") > vkey(v):
        return None
    for _, m, text in it.crs:
        if vkey(m.get("version") or "pending") > vkey(v):
            break
        st = apply_cr(st, text)
    return st
