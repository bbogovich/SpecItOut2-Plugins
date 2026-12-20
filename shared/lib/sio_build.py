"""sio_build — build and check of the SpecItOut documents tool: item rendering, page plans, revision
history merge, diagrams, build_tier, the site configuration, check_tier and the `requires` order.
Split out of sio_docs.py.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path

from sio_items import Item, PLACEMENT, parse_fm, state_hash
from sio_changes import ApplyError
from sio_tiers import Tier, alias_index, area_of, load_changesets, load_project, load_tier, never_released, read_areas, replay, split_ref, state_at, upstream_index, upstream_tiers, vkey


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

SLOT = re.compile(r"^<!-- slot: ([\w.-]+) -->$", re.M)
CHANGES_SLOT = "<!-- changes -->"
REV_HEAD = re.compile(r"^## Revision history\s*$", re.M)


class _Blank(dict):
    """Heading fields: one the item lacks renders empty instead of failing the build."""
    def __missing__(self, key):
        return ""


def item_heading(t: Tier, it: Item) -> str:
    fields = _Blank({k: v for k, v in it.meta.items() if isinstance(v, str)}, id=it.id, title=it.meta.get("title", ""))
    return re.sub(r"( · )+(?= — )| · $", "", t.collections[it.kind].get("heading", "### {id} — {title}").format_map(fields))


def render_item(t: Tier, it: Item) -> str:
    c = t.collections[it.kind]
    fields = _Blank({k: v for k, v in it.meta.items() if isinstance(v, str)}, id=it.id, title=it.meta.get("title", ""))
    head = item_heading(t, it)
    prose = it.state.files.get("prose.md", "").rstrip("\n")
    req = it.meta.get("requires") or []
    if req:
        prose = f"**Requires:** {', '.join(str(r) for r in req)}" + (f"\n\n{prose}" if prose else "")
    out = f"{head}\n\n{prose}" if prose else head
    import fnmatch
    for pat in c.get("render_files", []):
        for rel in sorted(r for r in it.state.files if fnmatch.fnmatch(r, pat)):
            fm, body = parse_fm(it.state.files[rel])
            if fm:
                qid = f"{it.id}.{fm.get('id', Path(rel).stem)}" if not str(fm.get("id", "")).startswith(it.id) else fm["id"]
                out += f"\n\n**{qid} — {fm.get('title', '')}**\n\n{body.strip()}"
            else:
                out += f"\n\n{body.strip()}"
    mode = c.get("render", "prose")
    if mode == "clauses" and it.state.clauses:
        facts = [f"**{k.capitalize()}.** {', '.join(v) if isinstance(v, list) else v}"
                 for k, v in it.meta.items() if k in ("level", "tech", "store", "parent", "scope", "realizes", "constrains", "decisions") and v]
        rows = ["| | Statement |", "|---|---|"]
        for lab, txt in it.state.clauses:
            m = FIELD.match(txt)
            rows.append(f"| {lab} | {txt.replace('|', '&#124;').replace(chr(10), '<br>')} |")
        out += ("\n\n" + " · ".join(facts) if facts else "") + "\n\n" + "\n".join(rows)
    return out


def page_ids(t: Tier) -> dict[str, str]:
    """P53 page IDs -> narrative paths, from each narrative page's `page_id` front matter (D12)."""
    narrative = t.src / t.cfg.get("narrative", "narrative")
    out = {}
    for p in narrative.rglob("*.md"):
        pid = parse_fm(p.read_text()[:800] + "\n---\n")[0].get("page_id") if p.read_text().startswith("---") else None
        if pid:
            out[str(pid)] = p.relative_to(narrative).as_posix()
    return out


def resolve_page(t: Tier, page: str | None, ids: dict[str, str] | None = None) -> str | None:
    if not page or page.endswith(".md"):
        return page
    return (ids if ids is not None else page_ids(t)).get(page, page)


def page_items(t: Tier) -> dict[str, dict[str, list[Item]]]:
    pages: dict[str, dict[str, list[Item]]] = {}
    ids = page_ids(t)
    for it in t.items.values():
        if it.meta.get("status") in ("retired", "removed") and not t.cfg.get("render_retired"):
            continue
        page = resolve_page(t, it.meta.get("page"), ids)
        if not page:
            continue
        pages.setdefault(page, {}).setdefault(it.meta.get("slot") or "main", []).append(it)
    for slots in pages.values():
        for lst in slots.values():
            lst.sort(key=lambda i: (float(i.meta.get("order") or 0), i.id))
    return pages


def page_history_rows(t: Tier, page: str, sets: dict) -> dict[str, list[str]]:
    """Versions at which an item placed on `page` changed, with the change summaries."""
    rows: dict[str, list[str]] = {}
    ids = page_ids(t)
    for it in t.items.values():
        if resolve_page(t, it.meta.get("page"), ids) != page:
            continue
        for _, m, _ in it.crs:
            v = m.get("version")
            if v and v != "pending":
                rows.setdefault(v, []).append(m.get("summary") or f"{it.id} changed")
        if it.meta.get("rev") in ("0", 0, None) and it.meta.get("version") not in (None, "pending"):
            v = it.meta["version"]
            rows.setdefault(v, []).append(f"New {it.id}: {it.meta.get('title')}")
    return rows


def parse_table(block: str) -> list[list[str]]:
    rows = []
    for ln in block.split("\n"):
        if ln.startswith("|") and not re.match(r"^\|\s*-", ln):
            rows.append([c.strip() for c in ln.strip().strip("|").split(" | ")])
    return rows


def merge_history(text: str, gen: dict[str, list[str]], sets: dict, at: str | None = None) -> tuple[str, str | None, str | None]:
    """Add a revision-history row for every generated version not already present.
    Returns the page text and its newest version and date."""
    m = REV_HEAD.search(text)
    if not m:
        return text, None, None
    head, tail = text[: m.end()], text[m.end():]
    lines = tail.split("\n")
    tbl = [i for i, ln in enumerate(lines) if ln.startswith("|")]
    if not tbl:
        return text, None, None
    first, last = tbl[0], tbl[-1]
    existing = {ln.split("|")[1].strip() for ln in lines[first + 2: last + 1]}
    new_rows = [(v, s) for v, s in gen.items() if v not in existing]
    body = lines[first + 2: last + 1]
    if at:
        body = [ln for ln in body if vkey(ln.split("|")[1].strip()) <= vkey(at)]
    for v, summaries in new_rows:
        body.append(f"| {v} | {sets.get(v, {}).get('date', '')} | {'; '.join(dict.fromkeys(summaries))} |")
    if new_rows:
        body.sort(key=lambda ln: vkey(ln.split("|")[1].strip()), reverse=True)
    lines[first + 2: last + 1] = body
    lines[first + 2: last + 1] = body
    if not body:
        return head + "\n".join(lines), None, None
    newest = body[0].split("|")
    return head + "\n".join(lines), newest[1].strip(), newest[2].strip()


def render_changes_table(t: Tier, sets: dict, gen_pages: dict[str, set[str]]) -> str:
    out = ["| Version | Date | Pages | Summary |", "|---|---|---|---|"]
    for v in sorted(sets, key=vkey, reverse=True):
        s = sets[v]
        pages = s.get("pages") or sorted(gen_pages.get(v, set()))
        pages_txt = s.get("pages_text") or ", ".join(f"`{p}`" for p in pages)
        out.append(f"| {v} | {s.get('date', '')} | {pages_txt} | {s['summary']} |")
    return "\n".join(out)


DIAGRAM = re.compile(r"^<!-- diagram: (er|components)( page)? -->$", re.M)   # `page`: only this page's elements
FIELD = re.compile(r"^([\w.]+): ([\w<>|()\[\].-]+)")
CARD = {"0..1": "|o", "1": "||", "0..*": "o{", "1..*": "|{"}


def _node(i: str) -> str:
    return i.replace("-", "_")


def mermaid_text(text: str, limit: int | None = None) -> str:
    """Text safe inside a quoted Mermaid label: no backticks (a Markdown string to Mermaid) or double quotes,
    cut at a word boundary."""
    text = text.replace("`", "").replace('"', "'").strip()
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text


def diagram(t: Tier, kind: str, page: str | None = None) -> str:
    """Mermaid generated from the items, so a diagram can never disagree with the model. With `page` (a narrative
    page's path), a component diagram shows the elements placed on that page and the elements they use."""
    if kind == "er":
        out = ["```mermaid", "erDiagram"]
        ents = sorted((i for i in t.items.values() if i.kind == "model" and i.meta.get("level", "entity") == "entity"), key=lambda i: i.id)
        for e in ents:
            name = re.sub(r"\W", "", e.meta.get("title", e.id))
            out.append(f"  {name} {{")
            for lab, txt in e.state.clauses:
                m = FIELD.match(txt) if lab.startswith("F") else None
                if m:
                    typ = re.sub(r"\W", "_", m.group(2).split("(")[0])
                    key = " PK" if "· key" in txt or "· unique" in txt else ""
                    out.append(f"    {typ} {m.group(1).replace('.', '_')}{key}")
            out.append("  }")
        for e in ents:
            src = re.sub(r"\W", "", e.meta.get("title", e.id))
            for lab, txt in e.state.clauses:
                m = re.match(r"^([\w-]+): → (M-[A-Z]+-\d+) \(([0-9.*]+)\)", txt) if lab.startswith("R") else None
                if m and m.group(2) in t.items:
                    dst = re.sub(r"\W", "", t.items[m.group(2)].meta.get("title"))
                    out.append(f'  {src} ||--{CARD.get(m.group(3), "o{")} {dst} : "{m.group(1)}"')
        return "\n".join(out + ["```"])
    out = ["```mermaid", "flowchart LR"]
    els = sorted((i for i in t.items.values() if i.kind == "architecture"), key=lambda i: i.id)
    if page is not None:
        ids = page_ids(t)
        own = [e for e in els if resolve_page(t, e.meta.get("page"), ids) == page]
        used = {m.group(1) for e in own for lab, txt in e.state.clauses if lab.startswith("U")
                for m in [re.match(r"^uses (A-[A-Z]+-\d+)", txt)] if m}
        nodes = [e for e in els if e in own or e.id in used]
        els = own
    else:
        nodes = els
    for e in nodes:
        out.append(f'  {_node(e.id)}["{mermaid_text(str(e.meta.get("title")))}<br/><small>{e.id} · {e.meta.get("level", "")}</small>"]')
    shown = {e.id for e in nodes}
    for e in els:
        for lab, txt in e.state.clauses:
            m = re.match(r"^uses (A-[A-Z]+-\d+)(?: — (.*))?", txt) if lab.startswith("U") else None
            if m and m.group(1) in t.items and m.group(1) in shown:
                label = mermaid_text((m.group(2) or "").split(";")[0], 40)
                out.append(f'  {_node(e.id)} -->|"{label}"| {_node(m.group(1))}' if label else f"  {_node(e.id)} --> {_node(m.group(1))}")
    return "\n".join(out + ["```"])


def build_tier(t: Tier, out_docs: Path | None = None, at: str | None = None) -> dict[str, str]:
    """Returns {docs-relative path: text} for every generated page, and writes them."""
    out_docs = out_docs or t.docs
    sets = load_changesets(t)
    if at:
        sets = {v: s for v, s in sets.items() if vkey(v) <= vkey(at)}
        for iid in list(t.items):
            it = t.items[iid]
            st = state_at(it, at)
            if st is None:
                del t.items[iid]
                continue
            for k in PLACEMENT:   # layout is not versioned: keep today's placement
                if k in it.meta:
                    st.meta[k] = it.meta[k]
            it.state = st
            it.crs = [c for c in it.crs if vkey(c[1].get("version") or "pending") <= vkey(at)]
    if plans_mode(t):
        result = site_of(t).build()
        write_docs(out_docs, result)
        return result
    placed = page_items(t)
    narrative = t.src / t.cfg.get("narrative", "narrative")
    result: dict[str, str] = {}
    gen_pages: dict[str, set[str]] = {}
    for page in placed:
        for v in page_history_rows(t, page, sets):
            gen_pages.setdefault(v, set()).add(page)
    for p in sorted(narrative.rglob("*")):
        rel = p.relative_to(narrative).as_posix()
        if p.is_dir():
            continue
        if p.suffix != ".md":
            result[rel] = p.read_bytes()   # assets pass through
            continue
        text = p.read_text()
        slots = placed.get(rel, {})

        def fill(m: re.Match) -> str:
            items = slots.get(m.group(1), [])
            joiner = t.cfg.get("joiner", "\n\n---\n\n")
            return joiner.join(render_item(t, it) for it in items)

        text = SLOT.sub(fill, text)
        text = DIAGRAM.sub(lambda m: diagram(t, m.group(1), rel if m.group(2) else None), text)
        if CHANGES_SLOT in text:
            text = text.replace(CHANGES_SLOT, render_changes_table(t, sets, gen_pages))
            gen = {}   # the generated change history needs no rows about itself
        else:
            gen = page_history_rows(t, rel, sets)
        text, newest, date = merge_history(text, gen, sets, at)
        if at and newest is None and REV_HEAD.search(text):
            continue   # the page did not exist yet at that version
        meta, body = parse_fm(text)
        vk = t.cfg.get("page_version_key", "spec_version")
        if meta and newest and (at or vkey(newest) > vkey(meta.get(vk) or "0.0.0")):
            fm_text = text[: len(text) - len(body)]
            fm_text = re.sub(rf"^{vk}: .*$", f"{vk}: {newest}", fm_text, count=1, flags=re.M)
            if date:
                fm_text = re.sub(r"^updated: .*$", f"updated: {date}", fm_text, count=1, flags=re.M)
            text = fm_text + body
        result[rel] = text
    write_docs(out_docs, result)
    return result


def plans_mode(t: Tier) -> bool:
    return t.cfg.get("pages") == "plans"


def pages_module():
    """sio_pages, beside this file (imported on demand: only page-plan tiers need it)."""
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import sio_pages
    return sio_pages


def site_of(t: Tier):
    """The page-plan site of a tier (sio_pages.Site), with the upstream tiers of the same project it cites."""
    sio_pages = pages_module()
    ups = upstream_tiers(t)            # in place, or another repository's (resolved, never linked)
    site = sio_pages.Site(t, ups)
    proj_docs = (t.root / load_project(t.root).get("docs", "docs")).resolve()
    for u in ups:                      # an upstream tier in the same site: its items link to their pages there
        if not u.docs.resolve().is_relative_to(proj_docs) or not t.docs.resolve().is_relative_to(proj_docs):
            continue
        ids = page_ids(u)
        for it in u.items.values():
            page = resolve_page(u, it.meta.get("page"), ids)
            if page and it.id not in site.home:
                site.home[it.id] = (os.path.relpath(u.docs / page, t.docs), slugify(item_heading(u, it).lstrip("# ")))
    return site


def slugify(text: str) -> str:
    """Python-Markdown's default toc slug: the anchor MkDocs gives a heading."""
    import unicodedata
    v = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    v = re.sub(r"[^\w\s-]", "", v).strip().lower()
    return re.sub(r"[-\s]+", "-", v)


def write_docs(out_docs: Path | None, result: dict) -> None:
    if out_docs is not None:
        if out_docs.exists():
            for p in out_docs.rglob("*"):
                if p.is_file() and p.relative_to(out_docs).as_posix() not in result:
                    p.unlink()
        for rel, content in result.items():
            dst = out_docs / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                dst.write_bytes(content)
            else:
                dst.write_text(content)


def build_site_config(root: Path) -> None:
    """mkdocs.yml from site.yml; a tier built from page plans contributes the nav, generated from its outline."""
    proj = load_project(root)
    site = root / proj.get("site", "site.yml")
    out = root / proj.get("mkdocs", "mkdocs.yml")
    if site.exists():
        text = site.read_text()

        def outline(m: re.Match) -> str:     # `# outline: <tier>` in a nav: that tier's outline, under its prefix
            t = load_tier(root, m.group(2))
            nav = pages_module().outline_to_nav(t.src / "outline.md", t.docs_prefix).split("\n")[1:]
            return "\n".join(m.group(1) + ln[2:] for ln in nav if ln.strip())
        text = re.sub(r"^([ \t]*)# outline: (\S+)[ \t]*$", outline, text, flags=re.M)
        if not re.search(r"^nav:", text, re.M):
            for name in proj["tiers"]:
                t = load_tier(root, name)
                if plans_mode(t):
                    text = text.rstrip("\n") + "\n\n" + pages_module().outline_to_nav(t.src / "outline.md")
                    break
        pack = design_pack(root, proj)
        if pack and "mockitdown" not in text:      # R-DOCS-032: a design tier renders mockitdown; a site that configures it keeps its own
            pages_module()                         # puts shared/lib on sys.path
            import sio_mockitdown_site
            text = sio_mockitdown_site.add_mockitdown(text, pack) or text      # None: a shape it leaves alone (coverage says so)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# GENERATED by sio-docs build from " + site.relative_to(root).as_posix()
                       + " — edit that file, not this one.\n" + text)
    write_site_requirements(out.parent, out.read_text() if out.exists() else "", proj.get("generator", "zensical"),
                            mockitdown=design_pack(root, proj) is not None)


def design_pack(root: Path, proj: dict) -> str | None:
    """The mockup pack of the site's design tier (a page-plan tier with a `screens` collection), `base` when it names
    none; None when the site has no such tier (R-DOCS-032)."""
    for name in proj["tiers"]:
        t = load_tier(root, name)
        if plans_mode(t) and "screens" in (t.cfg.get("collections") or {}):
            pages_module()
            import sio_mockups
            return sio_mockups.tier_pack(t.cfg)[0] or "base"
    return None


def write_site_requirements(root: Path, cfg: str, generator: str = "zensical", mockitdown: bool = False) -> Path | None:
    """Policy docs-sites: every site has requirements.txt beside its mkdocs.yml, naming the Python packages that
    site needs. Written once from what the config uses; never overwritten (curated by hand). The site is built with
    Zensical, which reads mkdocs.yml, unless docs.json says `"generator": "mkdocs"`."""
    req = root / "requirements.txt"
    if req.exists() or not (root / "mkdocs.yml").exists():
        return None
    zen = generator != "mkdocs"
    lines = ["# Python dependencies of this documentation site — kept beside mkdocs.yml (policy docs-sites).",
             *(["# Built with Zensical (`zensical build`), which reads mkdocs.yml (generated from site.yml); Python 3.11+."]
               if zen else []),
             "# Install: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt",
             "zensical>=0.1.4,<0.2" if zen else "mkdocs>=1.6,<2"]
    if not zen and re.search(r"^\s*name:\s*['\"]?material\b", cfg, re.M):
        lines.append("mkdocs-material>=9.5,<10")      # Zensical ships the Material theme
    if "pymdownx" in cfg:              # Zensical 0.1 itself requires pymdown-extensions 13
        lines.append("pymdown-extensions>=10,<14" if zen else "pymdown-extensions>=10,<11")
    if mockitdown:                     # a design tier: mockitdown from PyPI, pinned to the minor version (R-DOCS-032.C3)
        lines.append("mockitdown[markdown]>=0.5,<0.6")
    m = re.search(r"^plugins:\s*\n((?:[ \t]+.*\n?)*)", cfg, re.M)
    other = sorted({n for n in re.findall(r"^\s*-\s*([\w-]+)", m.group(1) if m else "", re.M)} - {"search", "blog", "tags", "social", "offline", "privacy"})
    lines += [f"# TODO: the package providing the `{n}` plugin" for n in other]
    req.write_text("\n".join(lines) + "\n")
    return req


def write_map(t: Tier) -> Path:
    """primer/map.md: one line per item, the cheapest way for an agent to find anything."""
    lines = [f"# {t.cfg.get('title', t.name)} — item map (generated)", "",
             "id | kind | status | version r# | page | title", "---|---|---|---|---|---"]
    for it in sorted(t.items.values(), key=lambda i: i.id):
        m = it.meta
        lines.append(f"{it.id} | {it.kind} | {m.get('status')} | {m.get('version')} r{m.get('rev')} | "
                     f"{m.get('page') or '-'} | {m.get('title')}")
    p = t.src / "primer" / "map.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n")
    return p


# ---------------------------------------------------------------------------
# Check
# ---------------------------------------------------------------------------

def local_requires(t: Tier, it: Item) -> list[str]:
    """The item's prerequisites within this tier (qualified `Name:ID` prerequisites are another project's)."""
    return [str(r) for r in it.meta.get("requires") or [] if str(r) in t.items]


def requires_cycles(t: Tier) -> list[list[str]]:
    """Every cycle in the `requires` graph, each reported once, starting from its smallest ID."""
    seen, found = set(), []
    def walk(n: str, path: list[str]) -> None:
        if n in path:
            cyc = path[path.index(n):]
            if len(cyc) == 1:              # a self-reference: reported by its own check
                return
            k = cyc.index(min(cyc)); cyc = cyc[k:] + cyc[:k]
            if tuple(cyc) not in seen:
                seen.add(tuple(cyc)); found.append(cyc + [cyc[0]])
            return
        if len(path) > len(t.items):
            return
        for r in local_requires(t, t.items[n]):
            walk(r, path + [n])
    done: set[str] = set()
    for i in sorted(t.items):
        if i not in done:
            walk(i, [])
            done.add(i)
    return found


def requires_order(t: Tier, ids: list[str] | None = None) -> list[str]:
    """Items with every prerequisite before its dependents (ties by ID). With ids: their prerequisite closure."""
    want = set(t.items)
    if ids:
        want, todo = set(), list(ids)
        while todo:
            n = todo.pop()
            if n in t.items and n not in want:
                want.add(n); todo += local_requires(t, t.items[n])
    out, placed = [], set()
    while len(out) < len(want):
        ready = sorted(n for n in want - placed if all(r in placed or r not in want for r in local_requires(t, t.items[n])))
        if not ready:                      # a cycle: emit the rest by ID; check reports it
            ready = sorted(want - placed)
        for n in ready:
            out.append(n); placed.add(n)
    return out


def required_by(t: Tier, item_id: str) -> list[str]:
    return sorted(o.id for o in t.items.values() if item_id in local_requires(t, o))


def check_tier(t: Tier) -> list[str]:
    errs: list[str] = []
    sets = load_changesets(t)
    narrative = t.src / t.cfg.get("narrative", "narrative")
    pages = {p.relative_to(narrative).as_posix(): p.read_text() for p in narrative.rglob("*.md")}
    ids = set(t.items)
    idref = re.compile(t.cfg.get("ref_pattern", r"\b[A-Z]{1,4}(?:-[A-Z]+)*-\d+\b"))
    ups = upstream_tiers(t) if not plans_mode(t) else []
    up_ids = set(upstream_index(ups)[1])
    up_pre = {i.split(":")[-1].split("-")[0] + "-" for i in up_ids}
    aliases = {u.alias for u in ups if u.alias}
    former = alias_index(t.items)
    for old, it in former.items():
        if old in t.items:
            errs.append(f"{it.id}: alias {old} is also an item's ID")
    areas = read_areas(t)
    for it in t.items.values():
        m = it.meta
        if areas and area_of(it.id) and area_of(it.id) not in areas:
            errs.append(f"{it.id}: area {area_of(it.id)} is not in {t.cfg['source']}/areas.md")
        if m.get("id") != it.id:
            errs.append(f"{it.id}: front matter id {m.get('id')!r} differs from the folder name")
        try:
            st = replay(it)
            if state_hash(st) != state_hash(it.state):
                hint = (f" — recorded before its first release; sio-docs collapse {it.id} repairs it"
                        if never_released(it) and it.meta.get("version") != "pending" else "")
                errs.append(f"{it.id}: base.md + CRs do not reproduce the current files (drift){hint}")
        except ApplyError as e:
            errs.append(f"{it.id}: replay failed: {e}")
        if m.get("version") == "pending" and str(m.get("rev")) == "0":
            pass   # a new item is edited freely until its first release stamps it
        elif m.get("hash") != state_hash(it.state):
            errs.append(f"{it.id}: hash {m.get('hash')} != content {state_hash(it.state)} (edited without a change record)")
        if str(m.get("rev")) != str(len(it.crs)):
            errs.append(f"{it.id}: rev {m.get('rev')} but {len(it.crs)} change records")
        nums = [n for n, _, _ in it.crs]
        if nums != list(range(1, len(nums) + 1)):
            errs.append(f"{it.id}: change records are not numbered 1..n")
        if it.crs:
            lastv = it.crs[-1][1].get("version")
            if lastv != m.get("version"):
                errs.append(f"{it.id}: version {m.get('version')} != newest change record {lastv}")
        page = resolve_page(t, m.get("page")) if not plans_mode(t) else None
        if page and page not in pages:
            errs.append(f"{it.id}: page {page} has no narrative page")
        elif page and f"<!-- slot: {m.get('slot') or 'main'} -->" not in pages[page]:
            errs.append(f"{it.id}: slot {m.get('slot') or 'main'} not found on {page}")
        for k in ("source", "uses", "realizes", "requires", "serves", "constrains", "constrained_by", "scope"):
            if plans_mode(t):
                break                    # sio_pages checks a design tier's relations (they may cite upstream tiers)
            for ref in m.get(k) or []:
                base = split_ref(ref)[0]
                if base in up_ids:
                    continue
                if ":" in base and base.split(":")[0] in aliases:
                    errs.append(f"{it.id}: {k} cites {ref}, which is not in {base.split(':')[0]}'s {'/'.join(u.name for u in ups)}")
                    continue
                if base in former:
                    errs.append(f"{it.id}: {k} cites {ref}, renamed {former[base].id} (sio-docs rename rewrites it)")
                    continue
                if ref and base in ids or ":" in str(ref) or not idref.fullmatch(base):
                    continue
                if base.split("-")[0] + "-" in up_pre:
                    errs.append(f"{it.id}: {k} cites {ref}, which is not in the upstream {'/'.join(u.name for u in ups)}")
                    continue
                if t.cfg.get("external_prefixes") and str(ref).startswith(tuple(t.cfg["external_prefixes"])):
                    continue
                errs.append(f"{it.id}: {k} cites {ref}, which does not resolve")
        for ref in m.get("requires") or []:
            tgt = t.items.get(str(ref))
            if str(ref) == it.id:
                errs.append(f"{it.id}: requires itself")
            elif "." in str(ref) and ":" not in str(ref):
                errs.append(f"{it.id}: requires {ref} — a prerequisite is a whole item, not a clause")
            elif tgt and tgt.meta.get("status") in ("retired", "removed") and m.get("status") not in ("retired", "removed"):
                errs.append(f"{it.id}: requires {ref}, which is {tgt.meta.get('status')}")
        for _, cm, _ in it.crs:
            v = cm.get("version")
            if v not in ("pending", None) and v not in sets:
                errs.append(f"{it.id}: {cm.get('id')} cites version {v}, which has no change set")
    for cyc in requires_cycles(t):
        errs.append("requires cycle: " + " → ".join(cyc))
    vfile = t.src / "VERSION"
    if vfile.exists() and sets:
        newest = max(sets, key=vkey)
        if vfile.read_text().strip() != newest:
            errs.append(f"VERSION {vfile.read_text().strip()} != newest change set {newest}")
    # Generated docs must be current: rebuild in memory and compare.
    tmp = t.root / ".tt-check"
    if tmp.exists():
        shutil.rmtree(tmp)
    gen = build_tier(t, out_docs=tmp)
    shutil.rmtree(tmp)
    for rel, content in gen.items():
        p = t.docs / rel
        if not p.exists():
            errs.append(f"docs/{t.docs_prefix}{rel}: missing — run sio-docs build")
        elif (p.read_bytes() if isinstance(content, bytes) else p.read_text()) != content:
            errs.append(f"docs/{t.docs_prefix}{rel}: differs from the source — hand-edited, or run sio-docs build")
    if plans_mode(t):
        errs += site_of(t).check()[0]      # outline, page plans, relations, clauses, mockups, flows (P79 §16)
        return errs
    # Navigation: every nav target exists, every page is in the nav.
    proj = load_project(t.root)
    site = t.root / proj.get("site", "site.yml")
    if site.exists():
        nav_targets = set(re.findall(r":\s+([\w./-]+\.md)\s*$", site.read_text(), re.M))
        prefix = t.docs_prefix
        mine = {prefix + r for r in gen if r.endswith(".md")}
        for n in nav_targets:
            if n.startswith(prefix) and n not in mine:
                errs.append(f"nav: {n} is not a generated page")
        for r in sorted(mine - nav_targets):
            errs.append(f"nav: {r} is generated but not in the navigation")
    return errs
