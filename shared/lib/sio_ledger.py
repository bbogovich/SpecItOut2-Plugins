"""sio_ledger — the implementation ledger of the SpecItOut documents tool (`ledger record|status|diff|page`).
Split out of sio_docs.py.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from pathlib import Path

from sio_items import Item, dump_clauses, dump_fm, parse_bundle, parse_fm
from sio_changes import clause_ops
from sio_tiers import Tier, load_project, load_tier, state_at, vkey


# ---------------------------------------------------------------------------
# The implementation ledger (P74). One file per requirement in the implementation site, written only by
# `sio-docs ledger record`: front matter is the latest state, the table below it the history, newest first.
# Pending work is never stored: a requirement whose specification version is newer than the version its
# ledger records has changes waiting, and `ledger diff` names them clause by clause.
# ---------------------------------------------------------------------------

LEDGER_STATUS = ("in-progress", "implemented", "partial", "removed")
LEDGER_HEAD = "| Version | Date | Status | Issue | Change in the code | Pages |\n|---|---|---|---|---|---|\n"


def ledger_cfg(root: Path) -> dict:
    cfg = json.loads((root / ".specitout" / "docs.json").read_text()).get("ledger")
    if not cfg:
        raise SystemExit("no `ledger` block in .specitout/docs.json (dir, spec, site; see P74)")
    return cfg


def ledger_spec(root: Path, cfg: dict) -> Tier:
    sroot = (root / cfg.get("spec", ".")).resolve()
    tiers = list(load_project(sroot)["tiers"])
    return load_tier(sroot, cfg.get("spec_tier") or tiers[0])


def item_version_at(it: Item, v: str | None) -> str | None:
    """The version of the item's content as of spec version v (its last change at or before v); None if it did not exist."""
    base_p = it.folder / "base.md"
    vs = [(parse_bundle(base_p.read_text()) if base_p.exists() else it.state).meta.get("version")]
    vs += [m.get("version") for _, m, _ in it.crs]
    vs = [x for x in vs if x and x != "pending" and (v is None or vkey(x) <= vkey(v))]
    return max(vs, key=vkey) if vs else None


def ledger_read(path: Path) -> tuple[dict, list[str]]:
    fm, body = parse_fm(path.read_text())
    rows = [l for l in body.splitlines() if l.startswith("| ") and not l.startswith("| Version") and not l.startswith("|---")]
    return fm, rows


def ledger_state(root: Path, cfg: dict, t: Tier, at: str | None) -> list[tuple[str, str, str | None, str | None, dict]]:
    """(id, state, recorded version, specification version, ledger front matter) for every requirement."""
    ldir = root / cfg["dir"]
    recs = {p.stem: ledger_read(p)[0] for p in ldir.glob("*.md")} if ldir.exists() else {}
    out = []
    for rid in sorted(set(t.items) | set(recs)):
        it = t.items.get(rid)
        cur = item_version_at(it, at) if it else None
        live = it is not None and cur is not None and (it.meta.get("status") not in ("retired", "removed") or at)
        fm = recs.get(rid, {})
        have, st = fm.get("version"), fm.get("status")
        if it is not None and it.kind not in cfg.get("collections", [it.kind]):
            continue
        if not live:
            state = "removal pending" if fm and st != "removed" else None
        elif not fm:
            state = "not started"
        elif st == "in-progress":
            state = "in progress"
        elif vkey(have) < vkey(cur):
            state = "outdated"
        elif st == "partial":
            state = "partial"
        else:
            state = "implemented"
        if state:
            out.append((rid, state, have, cur, fm))
    return out


def cmd_ledger(root: Path, a) -> None:
    cfg = ledger_cfg(root)
    t = ledger_spec(root, cfg)
    ldir = root / cfg["dir"]
    if a.op == "record":
        rid = a.ids[0] if a.ids else None
        it = t.items.get(rid or "")
        if not it:
            raise SystemExit(f"{rid}: not a requirement of the specification at {cfg.get('spec')}")
        cur = item_version_at(it, a.at)
        ver = a.version or cur
        if ver is None or vkey(ver) > vkey(cur or "0.0.0"):
            raise SystemExit(f"{rid}: version {ver} is newer than the specification's {cur}")
        site = (root / cfg.get("site", cfg["dir"] + "/..")).resolve()
        links = []
        for pg in [x for x in (a.pages or "").split(",") if x]:
            if not (site / pg).exists():
                raise SystemExit(f"page {pg} does not exist under {site}")
            title = next((l[2:].strip() for l in (site / pg).read_text().splitlines() if l.startswith("# ")), pg)
            links.append(f"[{title}]({os.path.relpath(site / pg, ldir)})")
        if a.status != "in-progress" and not a.summary:
            raise SystemExit("--summary is required: describe the change in the code")
        date = a.date or _dt.date.today().isoformat()
        path = ldir / f"{rid}.md"
        rows = ledger_read(path)[1] if path.exists() else []
        cell = lambda x: str(x).replace("|", "&#124;").replace("\n", " ")
        row = (f"| {ver} | {date} | {a.status} | {('#' + str(a.issue)) if a.issue else ''} | {cell(a.summary or '')} | "
               f"{', '.join(links)} |")
        if rows and a.status != "in-progress" and rows[0].split(" | ")[2] == "in-progress" and rows[0].split(" | ")[0] == f"| {ver}":
            rows = rows[1:]                       # the in-progress row is completed by this one
        meta = {"requirement": rid, "title": it.meta.get("title"), "status": a.status, "version": ver, "date": date}
        if a.issue:
            meta["issue"] = str(a.issue)
        ldir.mkdir(parents=True, exist_ok=True)
        path.write_text(dump_fm(meta) + f"\n# {rid} — {it.meta.get('title')}\n\n"
                        + "<!-- written by `sio-docs ledger record`; never edit -->\n\n" + LEDGER_HEAD + "\n".join([row] + rows) + "\n")
        print(path)
    elif a.op == "status":
        rows = ledger_state(root, cfg, t, a.at)
        if a.ids:
            rows = [r for r in rows if r[0] in a.ids]
        if a.area:
            rows = [r for r in rows if r[0].startswith(f"R-{a.area}-")]
        if a.pending:
            rows = [r for r in rows if r[1] in ("outdated", "not started", "removal pending", "partial")]
        counts: dict[str, int] = {}
        for rid, state, have, cur, fm in rows:
            counts[state] = counts.get(state, 0) + 1
            print(f"{rid} · {state} · ledger {have or '—'} · spec {cur or '—'}" + (f" · #{fm['issue']}" if fm.get("issue") else ""))
        print("# " + ", ".join(f"{n} {k}" for k, n in sorted(counts.items())))
    elif a.op == "diff":
        for rid in a.ids:
            it = t.items.get(rid)
            fm = ledger_read(ldir / f"{rid}.md")[0] if (ldir / f"{rid}.md").exists() else {}
            have, cur = fm.get("version"), item_version_at(it, a.at) if it else None
            if it is None:
                print(f"## {rid} · no longer in the specification — remove its implementation")
            elif not have:
                print(f"## {rid} · not started · implement all of it at {cur}\n" + dump_clauses(it.state.clauses), end="")
            elif vkey(have) >= vkey(cur):
                print(f"## {rid} · current at {have}")
            else:
                sa, sb = state_at(it, have), state_at(it, a.at or cur)
                print(f"## {rid} · {have} → {cur}")
                print(clause_ops(sa, sb))
    elif a.op == "page":
        rows = ledger_state(root, cfg, t, a.at)
        site = (root / cfg.get("site", cfg["dir"] + "/..")).resolve()
        out = site / cfg.get("status_page", "requirements-status.md")
        # Link a ledger page only when the ledger is part of the site; a ledger kept outside it (VibeItOut's
        # implementation/ledger/) is never built, so a link to it would be broken on the published site.
        published = ldir.resolve().is_relative_to(site)
        link = lambda rid: (f"[{rid}]({os.path.relpath(ldir / (rid + '.md'), out.parent)})"
                            if published and (ldir / f"{rid}.md").exists() else rid)
        title = lambda rid: (t.items[rid].meta.get("title") if rid in t.items else "")
        text = ("# Requirements status\n\n<!-- generated by `sio-docs ledger page` from the ledger and the specification; never edit -->\n\n"
                f"Specification {cfg.get('spec')}{(' at ' + a.at) if a.at else ''}. A requirement is **outdated** when the specification changed it "
                "after the version recorded here; `sio-docs ledger diff <ID>` shows the clauses to apply.\n")
        for state, head in (("outdated", "Changes pending"), ("in progress", "In progress"), ("partial", "Partly implemented"),
                            ("removal pending", "Removed from the specification, still implemented"), ("not started", "Not started"),
                            ("implemented", "Implemented")):
            sel = [r for r in rows if r[1] == state]
            if not sel:
                continue
            text += f"\n## {head} ({len(sel)})\n\n| Requirement | Title | Implemented | Specification | Date | Issue |\n|---|---|---|---|---|---|\n"
            for rid, _, have, cur, fm in sel:
                text += (f"| {link(rid)} | {title(rid)} | {have or '—'} | {cur or '—'} | {fm.get('date', '')} | "
                         f"{('#' + str(fm['issue'])) if fm.get('issue') else ''} |\n")
        out.write_text(text)
        print(out)
