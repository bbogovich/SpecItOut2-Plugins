"""sio_pages — sites assembled from an outline and page plans (P79 §11–13, §16), used by sio_docs.py for a tier
whose docs.json entry says `"pages": "plans"` (the design tier).

Instead of slots, a tier like this has:

    outline.md           the site's navigation: a nested list of `- Title: path.md` and `- Section:` lines
    areas.md             area codes, a Markdown table: | Code | Slug | Title | Stage | Personas |
    narrative/**.md      page plans: prose with directives, one per page (other files pass through as assets)
    templates/<view>.md  how each kind renders (the plugin ships defaults; the tier overrides them)

Directives (each on a line of its own):

    <!-- each: <collection> [key=v1,v2 ...] -->            every matching item rendered in full by its template
    <!-- list: <collection> [key=...] template=<view> -->  an index: the template's first two lines are the table
                                                          header, the rest is one row per item
    <!-- include: <ID> [as=<view>] -->                     one item (in full unless `as` names another view)
    <!-- diagram: <ID> -->                                 a flow's generated (or overriding) flowchart

Filters: `area=`, `prefix=` (ID prefix), any front matter field. Items are ordered by their `order` placement key,
then by ID. Page plan front matter: `area` (for `{{area …}}`), `about: [ID]` (this page is that ID's home, e.g. a
persona page), and any other keys, which pass through to the generated page.

Templates use `{{expr}}` (and `{{#field}}…{{/field}}`, `{{^field}}…{{/field}}` for presence):

    {{id}} {{anchor}} {{title}} {{<field>}} {{prose}}  front matter, prose.md
    {{G}}                     the G clauses' text, joined          {{numbered S}} / {{list P}}  a numbered list
    {{bullets X with step}}   "- **2a** …" for X clauses citing a step ("S2 — …")      {{rows E}}  table rows
    {{clauses}}               a clause table     {{mockup}}  mockup + callouts     {{diagram}}  flowchart
    {{file NAME as=mermaid}}  a tracked file in a fence
    {{link F}} {{links F}}    IDs in field F as links (as=title: the title as link text); F = `id` (the item
                              itself), `^rel` (items whose `rel` cites this one), `a.b` (field b of the items in a)
    {{count <collection> [filters]}}   {{area title|stage|personas|code|slug}}   (page plans)
    {{expr|default}}          literal default (may hold {{…}});  {{expr|=field}}  another field as the default
    {{expr strip=.}}          strip trailing characters

A value with several lines (or one that starts a list, table, fence or HTML block) placed after text on a line is
set off as its own block. Standard library only.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import sio_mockitdown_site
import sio_mockups

DIRECTIVE = re.compile(r"^<!-- (list|each|include|diagram): (.*?) -->$", re.M)
SECTION = re.compile(r"\{\{([#^])(\w+)\}\}(.*?)\{\{/\2\}\}", re.S)
BLOCK_START = re.compile(r"^(- |\* |\d+\. |```|\| |<div|<table|!!! )")
ANCHOR = re.compile(r"\{ #([a-z][a-z0-9]*(?:-[a-z0-9]+)+) \}")
CLAUSE_LABEL = re.compile(r"^([A-Z]{1,3})\d+[a-z]?$")
STEP_CITE = re.compile(r"^S(\d+)[a-z]?\s+—\s+(.*)$", re.S)
MARKER = re.compile(r'class="mk"[^>]*>\s*(?:<span class="num">)?(\d+)<')
CALLOUT = re.compile(r"^(\d+)(?: @ (\d+),(\d+))?(?: → ([^:]+?))?: (.*)$")
MOCKITDOWN_LABEL = re.compile(r'\.id\(\s*"(E\d+)"\s*\)|@(E\d+)\b')        # `.id("E3")` (mockitdown); `@E3` (older drafts)
MOCKITDOWN_REF = re.compile(r'\.ref\(\s*"([^"]+)"\s*\)')
NODE = re.compile(r'^(start|action|decision|gate|agent|end)\s+"(.*?)"(?:\s+\[([A-Z]+(?:-[A-Z0-9]+)+)\])?(?:\s+→\s+(.*))?$')
NODE_EDGE = re.compile(r'^\s*(N\d+)(?:\s+"([^"]*)")?(?:\s+\(([^)]*)\))?\s*$')
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp")
RELATIONS = ("persona", "screens", "flow", "uxr", "realizes", "serves", "satisfies", "uses", "over", "applies_to",
             "affects", "supersedes", "requires", "design")
DOWNSTREAM = re.compile(r"^(?:[A-Za-z]+:)?(?:R|A|M|ADR|TC|IT)-[A-Z0-9-]*\d")
DESIGN_ID = re.compile(r"\b(?:UC|FL|SCR|DLG|UXR)-[A-Z0-9]+-\d+\b|\b(?:APP|PAT|ST|TOK|CMP|LIB|UXD|UXQ)-\d+\b")
PLAN_KEYS = {"area", "about", "page_id"}
SCOPE = re.compile(r"^(\S+?)\s*\(([^)]*)\)\s*$")   # `F-13 (E5 I3)`: the citing item's clauses it bears on


def ref_base(ref) -> str:
    m = SCOPE.match(str(ref).strip())
    return (m.group(1) if m else str(ref).strip()).split(".")[0]


def expressions(text: str):
    """(start, end, inner) of each top-level {{expr}}, nesting allowed (a default may hold {{…}});
    section markers {{#x}} {{^x}} {{/x}} are not expressions."""
    i, n = 0, len(text)
    while True:
        s = text.find("{{", i)
        if s < 0:
            return
        if text[s + 2:s + 3] in ("#", "^", "/"):
            i = s + 2
            continue
        depth, j = 1, s + 2
        while j < n and depth:
            if text.startswith("{{", j):
                depth, j = depth + 1, j + 2
            elif text.startswith("}}", j):
                depth, j = depth - 1, j + 2
            else:
                j += 1
        if depth:
            return
        yield s, j, text[s + 2:j - 2]
        i = j


def natural(s: str) -> list:
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def split_fm(text: str) -> tuple[list[str], str]:
    """Raw front-matter lines and the body (front matter is kept as written, minus plan-only keys)."""
    if not text.startswith("---\n"):
        return [], text
    end = text.find("\n---\n", 4)
    if end < 0:
        return [], text
    return text[4:end].split("\n"), text[end + 5:]


def fm_value(lines: list[str], key: str):
    for ln in lines:
        if ln.startswith(key + ":"):
            v = ln[len(key) + 1:].strip()
            if v.startswith("[") and v.endswith("]"):
                return [x.strip() for x in v[1:-1].split(",") if x.strip()]
            return v
    return None


def default_templates() -> Path:
    return Path(__file__).resolve().parent.parent / "templates" / "design" / "templates"


class Site:
    """One tier's page plans, with every item's home page known before anything is rendered."""

    def __init__(self, t, upstream: list | None = None):
        self.t = t
        self.cfg = t.cfg
        self.narr = t.src / t.cfg.get("narrative", "narrative")
        self.plans: dict[str, str] = {}
        self.assets: dict[str, bytes] = {}
        if self.narr.exists():
            for p in sorted(self.narr.rglob("*")):
                if p.is_file():
                    rel = p.relative_to(self.narr).as_posix()
                    if p.suffix == ".md":
                        self.plans[rel] = p.read_text()
                    elif p.name != ".DS_Store":
                        self.assets[rel] = p.read_bytes()
        # upstream items by citation key: bare, or qualified (`Calendar:F-3`) when two upstream tiers of one kind
        # (a shared design's definitions) could both have the ID; `canon` lists each item once, by its usual key
        self.upstream, self.canon = {}, {}
        kinds = [u.name for u in upstream or []]
        for u in upstream or []:
            alias = getattr(u, "alias", "")
            for i, it in u.items.items():
                key = f"{alias}:{i}" if kinds.count(u.name) > 1 and alias else i
                self.upstream[key] = self.canon[key] = it
                if alias:
                    self.upstream.setdefault(f"{alias}:{i}", it)
            for i, it in u.items.items():                # a renamed item is still found by its former IDs
                for old in it.meta.get("aliases") or []:
                    self.upstream.setdefault(str(old), it)
                    if alias:
                        self.upstream.setdefault(f"{alias}:{old}", it)
        self.aliases = {getattr(u, "alias", "") for u in upstream or []} - {""}
        self.areas = self._areas()
        self.area_idx = {a["code"]: n for n, a in enumerate(self.areas)}
        self.home: dict[str, tuple[str, str | None]] = {}
        self.full: dict[str, list[str]] = {}
        self.titles: dict[str, str] = {}
        self.errors: list[str] = []
        self.media: dict[str, bytes] = {}
        self._homes()

    # ---------------------------------------------------------------- structure
    def _areas(self) -> list[dict]:
        p = self.t.src / "areas.md"
        out = []
        if p.exists():
            for ln in p.read_text().split("\n"):
                cells = [c.strip() for c in ln.strip().strip("|").split("|")] if ln.startswith("|") else []
                if len(cells) >= 2 and not set(cells[0]) <= set("-: ") and cells[0] != "Code":
                    cells += [""] * (5 - len(cells))
                    out.append({"code": cells[0], "slug": cells[1], "title": cells[2], "stage": cells[3],
                                "personas": [x.strip() for x in cells[4].split(",") if x.strip()]})
        return out

    def directives(self, text: str) -> list[tuple[str, str, list[str], dict]]:
        out = []
        for m in DIRECTIVE.finditer(text):
            words = m.group(2).split()
            args = [w for w in words if "=" not in w]
            opts = dict(w.split("=", 1) for w in words if "=" in w)
            out.append((m.group(0), m.group(1), args, opts))
        return out

    def select(self, coll: str, opts: dict) -> list:
        if coll not in self.t.collections:
            self.errors.append(f"directive names collection {coll!r}, which this tier does not have")
            return []
        items = [it for it in self.t.items.values() if it.kind == coll
                 and (it.meta.get("status") not in ("retired", "removed") or self.cfg.get("render_retired"))]
        for k, v in opts.items():
            if k in ("template", "as"):
                continue
            vals = v.split(",")
            if k == "prefix":
                items = [it for it in items if it.id.startswith(tuple(p + "-" for p in vals))]
            else:
                items = [it for it in items if str(it.meta.get(k, "")) in vals]
        return sorted(items, key=lambda i: (float(i.meta.get("order") or 0), natural(i.id)))

    def _homes(self) -> None:
        for rel, text in self.plans.items():
            fm, body = split_fm(text)
            for i in fm_value(fm, "about") or []:
                self.home[i] = (rel, None)
                m = re.search(r"^# (.+)$", body, re.M)
                self.titles[i] = m.group(1).strip() if m else i
            for _, kind, args, opts in self.directives(text):
                if kind == "each":
                    items = self.select(args[0], opts) if args else []
                elif kind == "include" and args and "as" not in opts:
                    items = [self.t.items[args[0]]] if args[0] in self.t.items else []
                    if args[0] not in self.t.items:
                        self.errors.append(f"{rel}: include of {args[0]}, which is not an item")
                else:
                    items = []
                for it in items:
                    self.full.setdefault(it.id, []).append(rel)
                    self.home.setdefault(it.id, (rel, it.id.lower()))
        for rel, text in self.plans.items():           # hand-written pages: an anchor that spells an ID is its home
            for a in ANCHOR.findall(text):
                i = a.upper()
                if DESIGN_ID.fullmatch(i) and i not in self.home:
                    self.home[i] = (rel, a)

    # ---------------------------------------------------------------- links
    def title_of(self, i: str) -> str:
        it = self.t.items.get(i) or self.upstream.get(i)
        return (it.meta.get("title") if it else None) or self.titles.get(i) or i

    def link(self, i: str, page: str, as_title: bool = False) -> str:
        i = str(i).strip()
        m = SCOPE.match(i)
        if m:                                           # a scoped citation: link the ID, name the parts
            return f"{self.link(m.group(1), page, as_title)} ({', '.join(m.group(2).replace(',', ' ').split())})"
        labels = self.cfg.get("labels", {})
        if i in labels:
            return labels[i]
        text = self.title_of(i) if as_title else i
        h = self.home.get(i)
        if not h:
            return text
        target, anchor = h
        if target == page:
            href = f"#{anchor}" if anchor else os.path.basename(page)
        else:
            href = os.path.relpath(target, os.path.dirname(page) or ".") + (f"#{anchor}" if anchor else "")
        return f"[{text}]({href})"

    def related(self, it, field: str) -> list[str]:
        if field == "id":
            return [it.id]
        if field.startswith("^"):
            rel = field[1:]
            hits = [o for o in self.t.items.values() if it.id in [str(x) for x in as_list(o.meta.get(rel))]]
            hits.sort(key=lambda o: (self.area_idx.get(o.meta.get("area"), 999), natural(o.id)))
            return [o.id for o in hits]
        if "." in field:
            first, rest = field.split(".", 1)
            out: list[str] = []
            for x in as_list(it.meta.get(first)):
                o = self.t.items.get(str(x))
                if o:
                    out += [str(y) for y in self.related(o, rest) if str(y) not in out]
            return out
        return [str(x) for x in as_list(it.meta.get(field))]

    # ---------------------------------------------------------------- templates
    def template(self, view: str) -> str:
        for d in (self.t.src / "templates", default_templates()):
            p = d / f"{view}.md"
            if p.exists():
                return p.read_text().rstrip("\n")
        for d in (self.t.src / "templates", default_templates()):
            if (d / "item.md").exists():
                return (d / "item.md").read_text().rstrip("\n")
        return "### {{id}} {{title}} { #{{anchor}} }\n\n{{prose}}\n\n{{clauses}}"

    def view_of(self, it) -> str:
        return self.t.collections[it.kind].get("view") or "item"

    def render(self, it, page: str, view: str | None = None) -> str:
        return self.expand(self.template(view or self.view_of(it)), it, page).rstrip("\n")

    def sections(self, tpl: str, it) -> str:
        def repl(m: re.Match) -> str:
            present = bool(self.value(m.group(2), it, ""))
            return m.group(3) if present == (m.group(1) == "#") else ""
        prev = None
        while prev != tpl:
            prev, tpl = tpl, SECTION.sub(repl, tpl)
        return tpl

    def expand(self, text: str, it, page: str) -> str:
        text = self.sections(text, it)
        out: list[str] = []
        pos = 0
        for start, end, inner in expressions(text):
            out.append(text[pos:start])
            pos = end
            val = self.evaluate(inner, it, page)
            if val is None:                          # not an expression this module knows: leave it
                out.append(text[start:end])
                continue
            cur = "".join(out)
            at_line_start = cur == "" or cur.endswith("\n")
            if val and not at_line_start and ("\n" in val or BLOCK_START.match(val)):
                out = [cur.rstrip(" \t"), "\n\n", val]
            else:
                out.append(val)
        out.append(text[pos:])
        return "".join(out)

    def evaluate(self, expr: str, it, page: str) -> str | None:
        head, sep, default = split_default(expr)
        words = head.split()
        if not words:
            return None
        opts = dict(w.split("=", 1) for w in words if "=" in w and not w.startswith("="))
        words = [w for w in words if "=" not in w]
        if it is None and words[0] not in ("area", "count"):
            return None
        val = self.value(" ".join(words), it, page, opts)
        if val is None:
            return None
        if "strip" in opts:
            val = val.rstrip(opts["strip"])
        if not val and sep:
            if default.startswith("="):
                val = self.value(default[1:].strip(), it, page) or ""
            else:
                val = self.expand(default, it, page)
                if words[0] == "numbered":
                    val = "1. " + val
        return val

    def value(self, expr: str, it, page: str, opts: dict | None = None) -> str | None:
        opts = opts or {}
        w = expr.split()
        if not w:
            return ""
        head = w[0]
        if head == "area":
            a = next((x for x in self.areas if x["code"] == (self.page_area or "")), None)
            if not a or len(w) < 2:
                return ""
            if w[1] == "personas":
                return ", ".join(self.link(p, page, True) for p in a["personas"])
            return a.get(w[1], "")
        if head == "count":
            return str(len(self.select(w[1], opts))) if len(w) > 1 else ""
        if it is None:
            return None
        clauses = it.state.clauses
        if head in ("numbered", "list", "bullets", "rows") and len(w) >= 2:
            group = [(lab, txt) for lab, txt in clauses if letter(lab) == w[1]]
            if not group:
                return ""
            if head in ("numbered", "list"):
                return "\n".join(f"{n}. {txt}" for n, (_, txt) in enumerate(group, 1))
            if head == "rows":
                return "\n".join("| " + txt + " |" for _, txt in group)
            if w[2:4] == ["with", "step"]:
                seen: dict[str, int] = {}
                lines = []
                for _, txt in group:
                    m = STEP_CITE.match(txt)
                    if m:
                        n = seen[m.group(1)] = seen.get(m.group(1), 0) + 1
                        lines.append(f"- **{m.group(1)}{chr(96 + n)}** {m.group(2)}")
                    else:
                        lines.append(f"- {txt}")
                return "\n".join(lines)
            return "\n".join(f"- {txt}" for _, txt in group)
        if head in ("link", "links") and len(w) >= 2:
            ids = self.related(it, w[1])
            if head == "link":
                ids = ids[:1]
            return ", ".join(self.link(i, page, opts.get("as") == "title") for i in ids)
        if head == "prose":
            return it.state.files.get("prose.md", "").strip()
        if head == "anchor":
            return it.id.lower()
        if head == "id":
            return it.id
        if head == "clauses":
            if not clauses:
                return ""
            return "\n".join(["| | Statement |", "|---|---|"] + [f"| {lab} | {txt.replace('|', '&#124;')} |" for lab, txt in clauses])
        if head == "mockup":
            return self.mockup(it, page)
        if head == "diagram":
            return self.flowchart(it)
        if head == "file" and len(w) >= 2:
            txt = it.state.files.get(w[1])
            if txt is None:
                return ""
            fence = opts.get("as")
            return f"```{fence}\n{txt.rstrip(chr(10))}\n```" if fence else txt.rstrip("\n")
        if CLAUSE_LABEL.fullmatch(head + "1") and head.isupper():
            return " ".join(txt for lab, txt in clauses if letter(lab) == head)
        v = it.meta.get(head)
        if isinstance(v, list):
            return ", ".join(str(x) for x in v)
        if v is True:
            return "true"
        return "" if v is None or v is False else str(v)

    # ---------------------------------------------------------------- mockups
    def mockup(self, it, page: str) -> str:
        files = it.state.files
        call = parse_callouts(files.get("callouts.md", ""))
        cl = callout_html(call) if call else ""
        if "mockup.html" in files:
            body = files["mockup.html"].rstrip("\n")
        else:
            md = sorted(r for r in files if r.endswith(".mockitdown"))
            img = sorted(r for r in files if r.lower().endswith(IMAGE_SUFFIXES) and "/" not in r)
            if md:
                body = "```mockitdown\n" + files[md[0]].rstrip("\n") + "\n```"
            elif img:
                media = f"assets/items/{it.id}/{img[0]}"
                self.media[media] = (it.folder / img[0]).read_bytes()
                src = os.path.relpath(media, os.path.dirname(page) or ".")
                marks = "".join(f'<div class="mk" style="left:{x}px;top:{y}px"><span class="num">{n}</span></div>'
                                for n, x, y, _, _ in call if x is not None)
                body = (f'<div class="sio-mock" markdown="0"><div class="mock image" style="position:relative">'
                        f'<img src="{src}" alt="{it.id} mockup">{marks}</div></div>')
            else:
                return ""
        return body + ("\n" + cl if cl else "")

    # ---------------------------------------------------------------- flows
    def flowchart(self, it) -> str:
        if "chart.mmd" in it.state.files:
            return "```mermaid\n" + it.state.files["chart.mmd"].rstrip("\n") + "\n```"
        nodes = parse_nodes(it.state.clauses)
        if not nodes:
            return ""
        shape = {"start": ("([", "])"), "end": ("([", "])"), "action": ("[", "]"), "decision": ("{", "}"),
                 "gate": ("[[", "]]"), "agent": ("[", "]")}
        cls = {"gate": ":::gate", "agent": ":::agent", "end": ":::done"}
        out = ["```mermaid", "flowchart TD"]
        for lab, n in nodes.items():
            o, c = shape[n["kind"]]
            out.append(f'  {lab}{o}"{n["label"]}"{c}{cls.get(n["kind"], "")}')
        for lab, n in nodes.items():
            for tgt, el, _ in n["edges"]:
                out.append(f'  {lab} -- "{el}" --> {tgt}' if el else f"  {lab} --> {tgt}")
        out += ["  classDef gate fill:#1d1d1f,color:#fff,stroke:#1d1d1f",
                "  classDef agent fill:#fff3d6,stroke:#f0c46b,color:#7a4b00",
                "  classDef done fill:#ddf3e4,stroke:#1a7f37,color:#1a7f37", "```"]
        return "\n".join(out)

    # ---------------------------------------------------------------- build
    def build(self) -> dict:
        result: dict = dict(self.assets)
        for rel, text in self.plans.items():
            result[rel] = self.render_plan(rel, text)
        result.update(self.media)
        return result

    page_area: str | None = None

    def render_plan(self, rel: str, text: str) -> str:
        fm, body = split_fm(text)
        self.page_area = fm_value(fm, "area")
        keep = [ln for ln in fm if not any(ln.startswith(k + ":") for k in PLAN_KEYS)]
        head = ("---\n" + "\n".join(keep) + "\n---\n") if keep else ""

        def directive(m: re.Match) -> str:
            kind = m.group(1)
            words = m.group(2).split()
            args = [x for x in words if "=" not in x]
            opts = dict(x.split("=", 1) for x in words if "=" in x)
            if kind == "each":
                return "\n\n".join(self.render(i, rel) for i in self.select(args[0], opts))
            if kind == "list":
                tpl = self.template(opts.get("template") or "summary").split("\n")
                rows = [self.expand("\n".join(tpl[2:]), i, rel) for i in self.select(args[0], opts)]
                return "\n".join(tpl[:2] + rows)
            it = self.t.items.get(args[0]) if args else None
            if it is None:
                return m.group(0)
            if kind == "include":
                return self.render(it, rel, opts.get("as"))
            return self.flowchart(it)

        body = DIRECTIVE.sub(directive, body)
        body = self.expand(body, None, rel)
        self.page_area = None
        return head + body

    def nav(self) -> str:
        return outline_to_nav(self.t.src / "outline.md")

    # ---------------------------------------------------------------- check
    def check(self) -> tuple[list[str], list[str]]:
        errs = list(dict.fromkeys(self.errors))
        warns: list[str] = []
        outline = outline_pages(self.t.src / "outline.md")
        if outline is None:
            errs.append("outline.md is missing")
        else:
            for p in outline:
                if p not in self.plans:
                    errs.append(f"outline: {p} has no page plan")
            for p in self.plans:
                if p not in outline:
                    errs.append(f"page plan {p} is not in the outline")
        known = set(self.t.items) | set(self.upstream) | set(self.home)
        pack, perrs = sio_mockups.tier_pack(self.cfg)
        errs += perrs
        ext = tuple(self.cfg.get("external_prefixes", []))
        labels = set(self.cfg.get("labels", {}))
        for it in sorted(self.t.items.values(), key=lambda i: natural(i.id)):
            m = it.meta
            rendered = self.full.get(it.id, [])
            if m.get("status") not in ("retired", "removed"):
                if not rendered:
                    errs.append(f"{it.id}: rendered in full on no page (add it to an each or include directive)")
                elif len(rendered) > 1:
                    errs.append(f"{it.id}: rendered in full on {len(rendered)} pages: {', '.join(rendered)}")
            allowed = self.t.collections[it.kind].get("letters")
            if allowed is not None:
                for lab, _ in it.state.clauses:
                    if letter(lab) not in allowed:
                        errs.append(f"{it.id}: clause {lab} — a {it.kind} item has no {letter(lab)} clauses ({allowed})")
            for k in RELATIONS:
                for ref in as_list(m.get(k)):
                    r = str(ref)
                    base = ref_base(r)
                    if DOWNSTREAM.match(r):
                        errs.append(f"{it.id}: {k} cites {r}, a downstream (specification or implementation) item")
                    elif base in known or r in labels or (ext and base.startswith(ext)):
                        continue
                    elif ":" in base and base.split(":")[0] not in self.aliases:
                        continue                                # another project's ID, not read here
                    else:
                        errs.append(f"{it.id}: {k} cites {r}, which does not resolve")
            labs = {lab for lab, _ in it.state.clauses}
            for lab, txt in it.state.clauses:
                mm = STEP_CITE.match(txt)
                if letter(lab) == "X" and mm and f"S{mm.group(1)}" not in labs:
                    errs.append(f"{it.id}: {lab} cites step S{mm.group(1)}, which does not exist")
            errs += self.check_mockup(it, labs, warns, known)
            errs += sio_mockups.check_item(it, pack)
            errs += self.check_flow(it, known)
            for rel, txt in it.state.files.items():
                if rel.endswith(".mmd") and rel != "chart.mmd":
                    for ref in sorted(set(DESIGN_ID.findall(txt))):
                        if ref not in known:
                            errs.append(f"{it.id}: {rel} cites {ref}, which does not resolve")
        return errs, warns + self.coverage()

    def check_mockup(self, it, labs: set, warns: list, known: set | None = None) -> list[str]:
        errs = []
        files = it.state.files
        call = parse_callouts(files.get("callouts.md", ""))
        nums = [c[0] for c in call]
        markers: list[int] | None = None
        if "mockup.html" in files:
            markers = [int(x) for x in MARKER.findall(files["mockup.html"])]
        elif any(r.endswith(".mockitdown") for r in files):
            src = next(files[r] for r in sorted(files) if r.endswith(".mockitdown"))
            for lab in sorted({a or b for a, b in MOCKITDOWN_LABEL.findall(src)}):
                if lab not in labs:
                    errs.append(f"{it.id}: the mockup tags {lab}, which is not an E clause")
            for ref in sorted(set(MOCKITDOWN_REF.findall(src))):
                for r in (x.strip() for x in ref.split(",") if x.strip()):
                    if DOWNSTREAM.match(r):
                        errs.append(f"{it.id}: the mockup's .ref cites {r}, a downstream item")
                    elif known is not None and ref_base(r) not in known and ":" not in r:
                        errs.append(f"{it.id}: the mockup's .ref cites {r}, which does not resolve")
        elif any(r.lower().endswith(IMAGE_SUFFIXES) for r in files):
            markers = [c[0] for c in call if c[1] is not None]
            for c in call:
                if c[1] is None:
                    errs.append(f"{it.id}: callout {c[0]} has no position on the image mockup (`{c[0]} @ x,y → …`)")
        if markers is not None and sorted(set(markers)) != sorted(set(nums)):
            only_m = sorted(set(markers) - set(nums))
            only_c = sorted(set(nums) - set(markers))
            if only_m:
                errs.append(f"{it.id}: mockup marker(s) {', '.join(map(str, only_m))} without a callout")
            if only_c:
                errs.append(f"{it.id}: callout(s) {', '.join(map(str, only_c))} without a marker in the mockup")
        for n, _, _, cites, _ in call:
            if not cites:
                warns.append(f"{it.id}: callout {n} cites no clause")
                continue
            for c in [x.strip() for x in cites.split(",") if x.strip()]:
                tgt, lab = (c.split(".", 1) if "." in c else (it.id, c))
                tlabs = labs if tgt == it.id else {l for l, _ in (self.t.items[tgt].state.clauses if tgt in self.t.items else [])}
                if lab not in tlabs:
                    errs.append(f"{it.id}: callout {n} cites {c}, which does not exist")
        return errs

    def check_flow(self, it, known: set) -> list[str]:
        nodes = parse_nodes(it.state.clauses)
        errs = []
        for lab, txt in it.state.clauses:
            if letter(lab) == "N" and lab not in nodes:
                errs.append(f"{it.id}: {lab} is not a node: kind \"label\" [SCREEN] → N… (start · action · decision · gate · agent · end)")
        for lab, n in nodes.items():
            if n["screen"] and n["screen"] not in known:
                errs.append(f"{it.id}: {lab} names {n['screen']}, which does not resolve")
            for tgt, _, cite in n["edges"]:
                if tgt not in nodes:
                    errs.append(f"{it.id}: {lab} leads to {tgt}, which is not a node")
                if cite:
                    ref, _, cl = cite.partition(".")
                    o = self.t.items.get(ref)
                    if o is None or (cl and cl not in {l for l, _ in o.state.clauses}):
                        errs.append(f"{it.id}: {lab} cites {cite}, which does not exist")
        chart = it.state.files.get("chart.mmd")
        if chart is not None and nodes:
            cnodes, cedges = parse_mermaid(chart)
            nl = {norm(n["label"]) for n in nodes.values()}
            cl = {norm(x) for x in cnodes.values()}
            for x in sorted(cl - nl):
                errs.append(f"{it.id}: chart.mmd node \"{x}\" matches no N clause")
            for x in sorted(nl - cl):
                errs.append(f"{it.id}: N clause \"{x}\" is not in chart.mmd")
            ne = {(norm(nodes[a]["label"]), norm(nodes[b]["label"]) if b in nodes else b, norm(el or ""))
                  for a, n in nodes.items() for b, el, _ in n["edges"]}
            ce = {(norm(cnodes.get(a, a)), norm(cnodes.get(b, b)), norm(el or "")) for a, b, el in cedges}
            for e in sorted(ce - ne):
                errs.append(f"{it.id}: chart.mmd edge {e[0]!r} → {e[1]!r}{' (' + e[2] + ')' if e[2] else ''} matches no N clause")
            for e in sorted(ne - ce):
                errs.append(f"{it.id}: N edge {e[0]!r} → {e[1]!r}{' (' + e[2] + ')' if e[2] else ''} is not in chart.mmd")
        return errs

    def coverage(self) -> list[str]:
        """P79 §16 warnings: they never fail a build."""
        out = []
        screens = [i for i in self.t.items.values() if i.kind == "screens"]
        cited = {str(s) for i in self.t.items.values() for s in as_list(i.meta.get("screens"))}
        for s in sorted(screens, key=lambda i: natural(i.id)):
            if s.id not in cited:
                out.append(f"{s.id}: no use case reaches this screen")
        flows_of = {str(r) for i in self.t.items.values() if i.kind == "flows" for r in as_list(i.meta.get("realizes"))}
        for u in sorted((i for i in self.t.items.values() if i.kind == "usecases"), key=lambda i: natural(i.id)):
            missing = [w for w, ok in (("a persona", u.meta.get("persona")), ("a flow", u.id in flows_of),
                                       ("a screen", u.meta.get("screens") or u.meta.get("screens") == []))
                       if not ok]
            if missing:
                out.append(f"{u.id}: no {' or '.join(missing)}")
        served = {ref_base(f) for i in self.t.items.values() for f in as_list(i.meta.get("serves"))}
        for key, f in sorted(((k, u) for k, u in self.canon.items() if re.fullmatch(r"F-\d+", u.id)), key=lambda x: natural(x[0])):
            if f.meta.get("status") in ("retired", "removed") or str(f.meta.get("design", "")).startswith("none"):
                continue
            if key not in served:
                out.append(f"{key}: no design item serves this feature (or `design: none` on the feature)")
        out += sio_mockups.coverage(self.t.items.values(), sio_mockups.tier_pack(self.cfg)[0], natural)
        if "screens" in (self.cfg.get("collections") or {}):
            out += sio_mockitdown_site.warnings(self.t.root, sio_mockups.tier_pack(self.cfg)[0])
        counts: dict[str, int] = {}
        for i in self.t.items.values():
            counts[str(i.meta.get("maturity") or "stub")] = counts.get(str(i.meta.get("maturity") or "stub"), 0) + 1
        out.append("maturity: " + ", ".join(f"{k} {counts[k]}" for k in ("stub", "draft", "review", "done") if k in counts))
        return out


# ---------------------------------------------------------------- helpers

def split_default(expr: str) -> tuple[str, str, str]:
    depth = 0
    for k, ch in enumerate(expr):
        if expr.startswith("{{", k):
            depth += 1
        elif expr.startswith("}}", k):
            depth -= 1
        elif ch == "|" and depth == 0:
            return expr[:k], "|", expr[k + 1:]
    return expr, "", ""


def as_list(v) -> list:
    if v is None or v == "":
        return []
    return v if isinstance(v, list) else [v]


def letter(label: str) -> str:
    m = CLAUSE_LABEL.match(label)
    return m.group(1) if m else label


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("<br/>", " ").replace("<br>", " ")).strip().strip('"')


def parse_callouts(text: str) -> list[tuple[int, int | None, int | None, str | None, str]]:
    """callouts.md: `N → E2, S1: text` (or `N: text`, or `N @ x,y → …: text` for an image); continuation lines
    are indented."""
    out: list = []
    for ln in text.split("\n"):
        m = CALLOUT.match(ln)
        if m:
            out.append([int(m.group(1)), int(m.group(2)) if m.group(2) else None,
                        int(m.group(3)) if m.group(3) else None, m.group(4), m.group(5)])
        elif ln.strip() and out and ln[:1].isspace():
            out[-1][4] += " " + ln.strip()
    return [tuple(x) for x in out]


def md_inline(s: str) -> str:
    """The inline Markdown a callout uses, as HTML: `code`, **strong**, _em_ / *em*, [text](url)."""
    parts = re.split(r"(`[^`]+`)", s)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{p[1:-1]}</code>")
            continue
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", p)
        p = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", p)
        p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', p)
        out.append(p)
    return "".join(out)


def html_inline_to_md(s: str) -> str:
    """The reverse of md_inline, for migrating hand-written callout HTML."""
    s = re.sub(r"<code>(.*?)</code>", r"`\1`", s)
    s = re.sub(r"<strong>(.*?)</strong>", r"**\1**", s)
    s = re.sub(r"<em>(.*?)</em>", r"_\1_", s)
    return re.sub(r'<a href="([^"]+)">(.*?)</a>', r"[\2](\1)", s)


def callout_html(call: list) -> str:
    rows = "\n".join(f'<div><span class="num">{n}</span>{md_inline(txt)}</div>' for n, _, _, _, txt in call)
    return f'<div class="calloutlist">\n{rows}\n</div>'


def parse_nodes(clauses: list[tuple[str, str]]) -> dict[str, dict]:
    nodes: dict[str, dict] = {}
    for lab, txt in clauses:
        if letter(lab) != "N":
            continue
        m = NODE.match(txt.strip())
        if not m:
            continue
        edges = []
        for part in (m.group(4) or "").split("|"):
            e = NODE_EDGE.match(part) if part.strip() else None
            if e:
                edges.append((e.group(1), e.group(2), e.group(3)))
        nodes[lab] = {"kind": m.group(1), "label": m.group(2), "screen": m.group(3), "edges": edges}
    return nodes


_SHAPE = re.compile(r"([A-Za-z_][\w]*)\s*(\(\[(.*?)\]\)|\[\[(.*?)\]\]|\{\{(.*?)\}\}|\[(.*?)\]|\{(.*?)\}|\(\((.*?)\)\)|\((.*?)\))(?::::\w+)?")
_EDGE = re.compile(r"\s*(?:--\s+(.+?)\s+-->|-->\|([^|]*)\||-->|-\.->|==>)\s*")


def parse_mermaid(text: str) -> tuple[dict[str, str], list[tuple[str, str, str | None]]]:
    """Nodes (id -> label) and edges (from, to, label) of a Mermaid flowchart, as hand-drawn charts write them."""
    nodes: dict[str, str] = {}
    edges: list[tuple[str, str, str | None]] = []
    for ln in text.split("\n"):
        s = ln.strip()
        if not s or s.startswith(("flowchart", "graph", "classDef", "class ", "%%", "style ", "linkStyle", "subgraph", "end")):
            continue
        segs = []
        pos = 0
        labels = []
        for m in _EDGE.finditer(s):
            segs.append(s[pos:m.start()])
            labels.append(m.group(1) or m.group(2))
            pos = m.end()
        segs.append(s[pos:])
        ids = []
        for seg in segs:
            m = _SHAPE.match(seg.strip())
            if m:
                lab = next(g for g in m.groups()[2:] if g is not None)
                nodes.setdefault(m.group(1), lab)
                ids.append(m.group(1))
            else:
                ids.append(seg.strip().split(":::")[0])
        for a, b, el in zip(ids, ids[1:], labels):
            edges.append((a, b, el))
    return nodes, edges


def outline_pages(path: Path) -> list[str] | None:
    if not path.exists():
        return None
    return [m.group(1) for m in re.finditer(r":\s+(\S+\.md)\s*$", path.read_text(), re.M)] + \
           [m.group(1) for m in re.finditer(r"^\s*- (\S+\.md)\s*$", path.read_text(), re.M)]


def outline_to_nav(path: Path, prefix: str = "") -> str:
    """outline.md (a nested Markdown list) as an MkDocs `nav:` block; `prefix` is the tier's path in docs/."""
    if not path.exists():
        return ""
    out = ["nav:"]
    for ln in path.read_text().split("\n"):
        m = re.match(r"^(\s*)- (.+?)\s*$", ln)
        if not m:
            continue
        depth = len(m.group(1).replace("\t", "    ")) // 4
        entry = m.group(2)
        if prefix:
            entry = re.sub(r"^([^:]+: )(?!https?://)(\S+\.md)$", lambda x: x.group(1) + prefix + x.group(2), entry)
            if entry.endswith(".md") and ":" not in entry:
                entry = prefix + entry
        out.append("  " + "    " * depth + "- " + entry)
    return "\n".join(out) + "\n"
