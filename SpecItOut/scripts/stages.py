#!/usr/bin/env python3
"""sio stage steps — the Test, Correct and Deliver stages, coverage, queue planning and configuration.

    sio items add --work-item W --issue N --kind verify|accept --ref CITATION.. --title T
                  [--steps S] [--expected E] [--manual-why W] [--replaces V-n.k]
    sio items result ITEM --outcome pass|fail|skip [--observed T] [--bug]
                  an `agent:` actor records an observation; a `human:` actor decides the item
    sio items status [--work-item W]           per work item: pending, passed, failed; accepted or not
    sio items accept --work-item W             the PO's acceptance (human actor; every acceptance item passed)
    sio correct file BUG --layer specification|architecture|design|definition --title T --body B [--run R]
                  file the correction in the layer at fault (design: the design tier's project), link it, hold the bug at spec-gap
    sio correct status [--release] [--run R]  bugs at spec-gap and their corrections; --release moves those
                  whose correction is approved or applied back to `diagnosed`
    sio release check [--since TAG] [--severity critical|high|medium|low]
                  the candidate (accepted work items, fixes since the last tag) and the readiness report
    sio release record VERSION --notes-file F --go-by human:ALIAS [--tag] [--override REASON]
                  the release record on the implementation site, the changelog index, optionally the tag
    sio coverage [--gaps] [--area A] [--by-cost N]
                  per requirement: clauses, tested clauses, ledger status, change count, token cost
    sio plan                                    open issues in waves by dependency and priority; cycles; blocked
    sio config show | check | set KEY VALUE [--apply]   ~/.claude/specitout.json (delegation, pricing, vault)

Items live in the implementation site, `verification/V-<issue>.json`, with `verification/index.md`
generated beside them; release records in `releases/v<version>.md` and `releases/index.md`.
JSON out; errors as {"error": …} with exit 1 (2 for usage). Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lifecycle as L  # noqa: E402

ROOT = L.ROOT
PRIORITY = {"critical": 0, "high": 1, "medium": 2, "low": 3, None: 4}


class Refused(Exception):
    pass


def out(obj) -> None:
    print(json.dumps(obj, indent=1))


def actor() -> str:
    return os.environ.get("SPECITOUT_ACTOR") or ""


def today() -> str:
    return dt.date.today().isoformat()


def sio_json(*args: str) -> dict:
    """An issue-client call that raises Refused with the client's own message."""
    r = subprocess.run([*L.SIO, *args], capture_output=True, text=True)
    if r.returncode:
        msg = (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else f"sio {args[0]} failed"
        try:
            msg = json.loads(msg).get("error") or msg
        except (ValueError, AttributeError):
            pass
        raise Refused(msg)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"raw": r.stdout}


# ---------------------------------------------------------------------------
# where things are
# ---------------------------------------------------------------------------

def norm(kind: str) -> str:
    return {"spec": "specification"}.get(kind, kind)


def chain(proj: Path) -> dict[str, dict]:
    """Every project up the chain, this one included: name -> {path, kinds, version, upstream}."""
    found: dict[str, dict] = {}
    todo, seen = [proj.resolve()], set()
    while todo:
        p = todo.pop(0).resolve()
        if p in seen or not (p / ".specitout" / "sdd.json").exists():
            continue
        seen.add(p)
        e = L.env(p)
        ver = next((t["version"] for t in e["tiers"].values() if t.get("version") and Path(t["repository"]) == p), None)
        found[e["project"]] = {"path": p, "kinds": [norm(k) for k in e["kind"]], "version": ver,
                               "upstream": {n: {"path": (p / c["repository"]).resolve(), "pin": c.get("pin") or e.get("pin")}
                                            for n, c in (e.get("upstream") or {}).items()}}
        for t in e["tiers"].values():
            todo.append(Path(t["repository"]))
        for u in found[e["project"]]["upstream"].values():
            todo.append(u["path"])
    return found


def project_for(proj: Path, kind: str) -> tuple[str, Path]:
    for name, c in chain(proj).items():
        if kind in c["kinds"]:
            return name, c["path"]
    raise Refused(f"no {kind} project found up the chain from {proj.name} (manifest tiers and upstream)")


def docs_cfg(proj: Path) -> dict:
    try:
        return json.loads((proj / ".specitout" / "docs.json").read_text())
    except (OSError, ValueError):
        return {}


def site_dir(proj: Path) -> Path:
    led = docs_cfg(proj).get("ledger") or {}
    return (proj / led["site"]).resolve() if led.get("site") else proj / ".specitout"


# ---------------------------------------------------------------------------
# items: verification (QA) and acceptance (PO)
# ---------------------------------------------------------------------------

def item_sets(proj: Path) -> list[tuple[Path, dict]]:
    d = site_dir(proj) / "verification"
    return [(p, json.loads(p.read_text())) for p in sorted(d.glob("V-*.json"))] if d.exists() else []


def item_state(it: dict) -> str:
    decided = [e for e in it.get("events", []) if e.get("decision")]
    if it.get("replaced_by"):
        return "replaced"
    return {"pass": "passed", "fail": "failed", "skip": "skipped"}[decided[-1]["outcome"]] if decided else "pending"


def summarize(s: dict) -> dict:
    items = [{"id": i["id"], "kind": i["kind"], "title": i["title"], "state": item_state(i),
              "observed": next((e["outcome"] for e in reversed(i.get("events", [])) if not e.get("decision")), None),
              "bugs": [e["bug"] for e in i.get("events", []) if e.get("bug")]} for i in s["items"]]
    live = [i for i in items if i["state"] != "replaced"]
    acc = [i for i in live if i["kind"] == "accept"]
    ver = [i for i in live if i["kind"] == "verify"]
    return {"set": s["id"], "issue": s["issue"], "work_item": s["work_item"], "items": items,
            "pending": sum(i["state"] == "pending" for i in live), "failed": sum(i["state"] == "failed" for i in live),
            "acceptable": bool(acc) and all(i["state"] == "passed" for i in acc)
                          and all(i["state"] in ("passed", "skipped") for i in ver),
            "accepted": s.get("accepted"), "delivered": s.get("delivered")}


def write_index(proj: Path) -> None:
    d = site_dir(proj) / "verification"
    md = ["# Verification and acceptance", "", "<!-- generated by `sio items`; never edit -->", "",
          "| Item | Work item | Kind | What | State |", "|---|---|---|---|---|"]
    for _, s in item_sets(proj):
        for i in s["items"]:
            md.append(f"| {i['id']} | {s['work_item']} | {'acceptance' if i['kind'] == 'accept' else 'verification'} "
                      f"| {i['title']} | {item_state(i)} |")
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("\n".join(md) + "\n")


def find_item(proj: Path, iid: str) -> tuple[Path, dict, dict]:
    for p, s in item_sets(proj):
        for i in s["items"]:
            if i["id"] == iid:
                return p, s, i
    raise Refused(f"no item {iid} (sio items status)")


def cmd_items(a) -> None:
    proj = L.find_project()
    if a.op == "add":
        if not (a.work_item and a.issue and a.kind and a.title and a.ref):
            raise Refused("add needs --work-item, --issue, --kind, --ref and --title")
        p = site_dir(proj) / "verification" / f"V-{a.issue}.json"
        s = json.loads(p.read_text()) if p.exists() else {"id": f"V-{a.issue}", "issue": a.issue, "work_item": a.work_item, "items": []}
        if s["work_item"] != a.work_item:
            raise Refused(f"V-{a.issue} belongs to work item {s['work_item']}")
        iid = f"V-{a.issue}.{len(s['items']) + 1}"
        if a.replaces:
            _, _, old = find_item(proj, a.replaces)
            if item_state(old) != "failed":
                raise Refused(f"{a.replaces} has not failed; only a failed item is replaced by a regression item")
            for o in s["items"]:
                if o["id"] == a.replaces:
                    o["replaced_by"] = iid
        s["items"].append({"id": iid, "kind": a.kind, "ref": a.ref, "title": a.title, "steps": a.steps,
                           "expected": a.expected, "manual_why": a.manual_why, "replaces": a.replaces,
                           "created": today(), "created_by": actor(), "events": []})
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(s, indent=1) + "\n")
        write_index(proj)
        out({"added": iid, "file": str(p)})
    elif a.op == "result":
        if not a.item or not a.outcome:
            raise Refused("result needs ITEM and --outcome")
        p, s, it = find_item(proj, a.item)
        if it.get("replaced_by"):
            raise Refused(f"{a.item} was replaced by {it['replaced_by']}")
        who = actor()
        ev = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "actor": who,
              "outcome": a.outcome, "observed": a.observed, "decision": who.startswith("human:")}
        if a.bug and a.outcome == "fail":
            refs = [r for r in it["ref"] if re.match(r"^([\w-]+:)?R-", r)]
            body = (f"Failed {it['kind']} item {it['id']} ({s['work_item']}): {it['title']}\n\n"
                    f"Expected: {it.get('expected') or '—'}\n\nObserved: {a.observed or '—'}\n\n"
                    f"Inherited: work item {s['work_item']} · refs {', '.join(it['ref'])} · verification issue #{s['issue']}\n")
            args = ["issues", "create", "--project", str(proj), "--type", "bug", "--title", f"{it['id']}: {it['title']} failed",
                    "--body", body]
            for r in refs:
                args += ["--spec-ref", r]
            made = sio_json(*args)
            ev["bug"] = (made.get("created") or {}).get("id")
        it.setdefault("events", []).append(ev)
        p.write_text(json.dumps(s, indent=1) + "\n")
        write_index(proj)
        out({"item": it["id"], "state": item_state(it), "decision": ev["decision"], "bug": ev.get("bug"),
             "note": None if ev["decision"] else "recorded as an observation; QA (verification) or the PO (acceptance) decides"})
    elif a.op == "status":
        sets = [summarize(s) for _, s in item_sets(proj) if not a.work_item or s["work_item"] == a.work_item]
        out({"sets": sets, "pending": sum(x["pending"] for x in sets), "failed": sum(x["failed"] for x in sets)})
    elif a.op == "accept":
        if not actor().startswith("human:"):
            raise Refused("acceptance is the Product Owner's: run with SPECITOUT_ACTOR=human:<alias>")
        done = []
        for p, s in item_sets(proj):
            if s["work_item"] != a.work_item:
                continue
            sm = summarize(s)
            if not sm["acceptable"]:
                raise Refused(f"{s['id']} is not acceptable: {sm['pending']} pending, {sm['failed']} failed "
                              "(every acceptance item passed; every verification item passed or skipped)")
            s["accepted"] = {"at": today(), "by": actor()}
            p.write_text(json.dumps(s, indent=1) + "\n")
            done.append(s["id"])
        if not done:
            raise Refused(f"no items for work item {a.work_item}")
        out({"accepted": a.work_item, "sets": done})


# ---------------------------------------------------------------------------
# correct: a cause above the code
# ---------------------------------------------------------------------------

LAYER = {"specification": ("specification", "correction"), "architecture": ("specification", "architecture"),
         "design": ("design", "correction"), "definition": ("definition", "correction")}


def cmd_correct(a) -> None:
    proj = L.find_project()
    me = L.env(proj)["project"]
    run = ["--run", a.run] if a.run else []
    if a.op == "file":
        if not (a.bug and a.layer and a.title and a.body):
            raise Refused("file needs BUG, --layer, --title and --body")
        kind, itype = LAYER[a.layer]
        try:
            name, up = project_for(proj, kind)
        except Refused:
            if kind != "design":
                raise
            name, up = project_for(proj, "definition")   # a project without a design tier: design objects (UX-n) in the definition
        bug = sio_json("issues", "show", str(a.bug), "--project", str(proj))
        # The label first: the client refuses `spec-gap` without spec references and an analysis comment,
        # and nothing is filed upstream for a bug that is not diagnosed.
        sio_json("issues", "label", str(a.bug), "--set", "spec-gap", "--project", str(proj), *run)
        body = f"{a.body}\n\nLayer at fault: {a.layer}. Filed from {me}#{a.bug}: {bug.get('title')}\n"
        base = ["issues", "create", "--project", str(up), "--title", a.title, "--body", body,
                "--link", f"filed-from:{me}#{a.bug}"]
        try:
            made = sio_json(*base, "--type", itype)
        except Refused:
            if itype == "correction":
                raise
            itype = "correction"          # a client without the architecture type: a correction says the layer
            made = sio_json(*base, "--type", itype)
        cid = (made.get("created") or {}).get("id")
        deps = [str(d) for d in bug.get("depends_on") or []] + [f"{name}#{cid}"]
        edit = ["issues", "edit", str(a.bug), "--project", str(proj), *run]
        for d in deps:
            edit += ["--depends-on", d]
        sio_json(*edit)
        sio_json("issues", "comment", str(a.bug), "--project", str(proj), "--body",
                 f"Upstream correction: {name}#{cid} ({a.layer}). The fix may start once it is approved; "
                 "it is verified after it is applied.")
        out({"bug": a.bug, "label": "spec-gap", "correction": f"{name}#{cid}", "type": itype, "project": str(up)})
    elif a.op == "status":
        projects = {n: c["path"] for n, c in chain(proj).items()}
        bugs = sio_json("issues", "list", "--project", str(proj), "--state", "open", "--label", "spec-gap").get("issues") or []
        rows = []
        for b in bugs:
            ups = []
            for d in b.get("depends_on") or []:
                m = re.match(r"^(.+)#(\d+)$", str(d))
                if not m or m.group(1) not in projects:
                    continue
                u = sio_json("issues", "show", m.group(2), "--project", str(projects[m.group(1)]))
                ups.append({"issue": str(d), "lifecycle": u.get("lifecycle"), "state": u.get("state")})
            approved = bool(ups) and all(u["lifecycle"] in ("approved", "applied") or u["state"] == "closed" for u in ups)
            applied = bool(ups) and all(u["lifecycle"] == "applied" or u["state"] == "closed" for u in ups)
            row = {"bug": b["id"], "title": b["title"], "corrections": ups, "may_start": approved, "verifiable": applied}
            if a.release and approved:
                sio_json("issues", "label", str(b["id"]), "--set", "diagnosed", "--project", str(proj), *run)
                sio_json("issues", "comment", str(b["id"]), "--project", str(proj), "--body",
                         "Upstream correction " + ("applied" if applied else "approved") + ": "
                         + ", ".join(u["issue"] for u in ups) + ". Back to `diagnosed`.")
                row["released"] = True
            rows.append(row)
        out({"spec_gap": rows})


# ---------------------------------------------------------------------------
# deliver: candidate, readiness, record
# ---------------------------------------------------------------------------

def git(proj: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=proj, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def release_check(proj: Path, since: str | None, severity: str) -> dict:
    since = since or git(proj, "describe", "--tags", "--abbrev=0", "--match", "v*") or None
    log = git(proj, "log", f"{since}..HEAD" if since else "HEAD", "--format=%H%x1f%s%x1f%b%x1e")
    commits, cited = [], set()
    for rec in filter(None, (x.strip() for x in log.split("\x1e"))):
        sha, subj, body = (rec.split("\x1f") + ["", ""])[:3]
        nums = {int(n) for n in re.findall(r"#(\d+)", subj + "\n" + body)}
        cited |= nums
        commits.append({"commit": sha[:10], "subject": subj, "issues": sorted(nums)})
    sets = [summarize(s) for _, s in item_sets(proj)]
    accepted = [s["work_item"] for s in sets if s["accepted"] and not s["delivered"]]
    try:
        issues = sio_json("issues", "list", "--project", str(proj), "--state", "all").get("issues") or []
    except Refused:
        issues = []
    fixes = [{"id": i["id"], "title": i["title"]} for i in issues if i["type"] == "bug" and i["id"] in cited
             and (i["state"] == "closed" or i.get("lifecycle") == "verified")]
    limit = PRIORITY[severity]
    open_bugs = [{"id": i["id"], "title": i["title"], "priority": i.get("priority")} for i in issues
                 if i["type"] == "bug" and i["state"] == "open" and PRIORITY.get(i.get("priority"), 4) <= limit]
    checks = []
    pend = [f"{s['set']}: {s['pending']} pending" for s in sets if s["accepted"] is None and s["pending"]]
    checks.append({"check": "no pending verification or acceptance items", "ok": not pend, "detail": pend})
    unacc = [s["work_item"] for s in sets if not s["accepted"] and not s["delivered"]]
    checks.append({"check": "every work item in test is accepted", "ok": not unacc, "detail": unacc})
    checks.append({"check": f"no open bugs at or above {severity}", "ok": not open_bugs, "detail": open_bugs})
    pins, ch = [], chain(proj)
    by_path = {c["path"]: c for c in ch.values()}
    for name, c in ch.items():
        for un, u in c["upstream"].items():
            cur = (by_path.get(u["path"]) or {}).get("version")
            if cur and u["pin"] != cur:
                pins.append(f"{name} pins {un}@{u['pin']}, which is at {cur}")
    checks.append({"check": "pins consistent along the chain", "ok": not pins, "detail": pins})
    sd = site_dir(proj)
    dirty = git(sd, "status", "--porcelain", "--", ".") if sd.exists() else ""
    ahead = git(sd, "rev-list", "--count", "@{u}..HEAD") if sd.exists() else ""
    checks.append({"check": "implementation site committed and pushed", "ok": not dirty and ahead in ("", "0"),
                   "detail": ([f"{len(dirty.splitlines())} uncommitted"] if dirty else []) + ([f"{ahead} unpushed"] if ahead not in ("", "0") else [])})
    led = L.docs(proj, "ledger", "status", check=False) if (docs_cfg(proj).get("ledger")) else ""
    outdated = [ln.split(" · ")[0] for ln in led.splitlines() if " · outdated · " in ln or " · in progress · " in ln]
    checks.append({"check": "no outdated or in-progress requirement in the ledger", "ok": not outdated, "detail": outdated})
    versions = {n: c["version"] for n, c in ch.items() if c["version"]}
    return {"since": since, "candidate": {"work_items": accepted, "fixes": fixes, "commits": len(commits),
                                          "versions": versions, "pin": L.env(proj).get("pin")},
            "commits": commits[:50], "readiness": {"ok": all(c["ok"] for c in checks), "checks": checks}}


def cmd_release(a) -> None:
    proj = L.find_project()
    rep = release_check(proj, a.since, a.severity)
    if a.op == "check":
        out(rep)
        return
    if not a.version or not a.notes_file or not a.go_by:
        raise Refused("record needs VERSION, --notes-file and --go-by")
    rv = L.env(proj).get("review") or {}
    if not a.go_by.startswith("human:") and rv.get("release") != "auto":
        raise Refused("the go/no-go is the Product Owner's: --go-by human:<alias> (review-policy)")
    if not rep["readiness"]["ok"] and not a.override:
        raise Refused("readiness report fails: " + "; ".join(c["check"] for c in rep["readiness"]["checks"] if not c["ok"])
                      + " — fix it, or pass --override with the PO's reason")
    rel = site_dir(proj) / "releases"
    page = rel / f"v{a.version}.md"
    if page.exists():
        raise Refused(f"{page} exists: a release record is permanent")
    notes = Path(a.notes_file).read_text().strip()
    c = rep["candidate"]
    md = ["---", f"version: {a.version}", f"date: {today()}", f"go: {a.go_by}",
          f"versions: {json.dumps(c['versions'])}", f"since: {rep['since'] or 'start'}"]
    md += [f"override: {json.dumps(a.override)}"] if a.override else []
    md += ["---", "", f"# Release {a.version}", "", "<!-- written by `sio release record`; never edit -->", "", notes, "",
           "## Work items", ""] + [f"- {w} — accepted" for w in c["work_items"]] + ["", "## Fixes", ""] \
        + [f"- #{f['id']} {f['title']}" for f in c["fixes"]] + ["", "## Readiness at the go", "",
                                                                  "| Check | Result | Detail |", "|---|---|---|"]
    md += [f"| {k['check']} | {'pass' if k['ok'] else 'FAIL'} | {', '.join(map(str, k['detail'])) or '—'} |"
           for k in rep["readiness"]["checks"]]
    rel.mkdir(parents=True, exist_ok=True)
    page.write_text("\n".join(md) + "\n")
    rows = []
    for p in sorted(rel.glob("v*.md"), key=lambda p: [int(x) if x.isdigit() else 0 for x in re.split(r"[.-]", p.stem[1:])], reverse=True):
        fm = dict(re.findall(r"^(version|date): (.+)$", p.read_text()[:600], re.M))
        rows.append(f"| [{fm.get('version', p.stem)}]({p.name}) | {fm.get('date', '')} |")
    (rel / "index.md").write_text("# Releases\n\n<!-- generated by `sio release record`; never edit -->\n\n"
                                  "| Version | Date |\n|---|---|\n" + "\n".join(rows) + "\n")
    for p, s in item_sets(proj):
        if s.get("accepted") and not s.get("delivered"):
            s["delivered"] = a.version
            p.write_text(json.dumps(s, indent=1) + "\n")
    res = {"record": str(page), "index": str(rel / "index.md"), "delivered": c["work_items"]}
    if a.tag:
        r = subprocess.run(["git", "tag", "-a", f"v{a.version}", "-m", f"Release {a.version} (go: {a.go_by})"],
                           cwd=proj, capture_output=True, text=True)
        if r.returncode:
            raise Refused(f"record written, tag failed: {r.stderr.strip()}")
        res["tag"] = f"v{a.version}"
    res["next"] = ["commit the site (docs branch)", f"git push origin v{a.version}", "publish-pages", "sdd-capture"]
    out(res)


# ---------------------------------------------------------------------------
# coverage and trace numbers
# ---------------------------------------------------------------------------

FM = re.compile(r"^---\n(.*?)\n---\n", re.S)


def front(text: str) -> dict:
    m = FM.match(text)
    d = {}
    for ln in (m.group(1).splitlines() if m else []):
        k, _, v = ln.partition(":")
        v = v.strip()
        d[k.strip()] = [x.strip() for x in v[1:-1].split(",") if x.strip()] if v.startswith("[") else v
    return d


def cmd_coverage(a) -> None:
    proj = L.find_project()
    _, spec = project_for(proj, "specification")
    cfg = docs_cfg(spec).get("tiers") or {}
    tier = cfg.get("spec") or cfg.get("specification") or {}
    coll = (tier.get("collections") or {}).get("requirements") or {"dir": "requirements", "file": "requirement.md"}
    reqdir = spec / (tier.get("source") or "spec") / coll["dir"]
    ledger = {}
    if docs_cfg(proj).get("ledger"):
        for ln in L.docs(proj, "ledger", "status", check=False).splitlines():
            parts = ln.split(" · ")
            if len(parts) >= 2 and parts[0].startswith("R-"):
                ledger[parts[0]] = parts[1]
    sys.path.insert(0, str(ROOT / "scripts"))
    import cost
    cost_by: dict[str, float] = {}
    cp = cost.costs_path(proj)
    for ln in (cp.read_text().splitlines() if cp.exists() else []):
        r = json.loads(ln)
        reqs = r.get("requirements") or []
        for q in reqs:
            cost_by[q] = cost_by.get(q, 0) + sum((r.get("tokens") or {}).get(k, 0) for k in cost.KEYS) / len(reqs)
    rows = []
    for f in sorted(reqdir.glob(f"*/{coll['file']}")):
        text = f.read_text()
        fm = front(text)
        rid = fm.get("id") or f.parent.name
        if fm.get("status") == "retired" or (a.area and not rid.startswith(f"R-{a.area}-")):
            continue
        labels = re.findall(r"^([CV]\d+):", text[FM.match(text).end() if FM.match(text) else 0:], re.M)
        tests = [front(t.read_text()) for t in sorted(f.parent.glob("TC-*.md"))]
        covered = {v for t in tests for v in (t.get("verifies") or [])}
        rows.append({"id": rid, "version": fm.get("version"), "clauses": len(labels),
                     "untested": [x for x in labels if x not in covered], "tests": len(tests),
                     "changes": len(list(f.parent.glob("CR-*.md"))), "ledger": ledger.get(rid),
                     "tokens": round(cost_by.get(rid, 0))})
    gaps = {"untested_clauses": [f"{r['id']}.{x}" for r in rows if r["tests"] for x in r["untested"]],
            "no_tests": [r["id"] for r in rows if not r["tests"]],
            "not_implemented": [r["id"] for r in rows if ledger and r["ledger"] in (None, "not started")],
            "outdated": [r["id"] for r in rows if r["ledger"] == "outdated"]}
    try:
        iss = sio_json("issues", "list", "--project", str(proj), "--state", "open").get("issues") or []
        gaps["issues_without_spec_ref"] = [i["id"] for i in iss if not i.get("spec_refs") and i["type"] not in ("bug",)]
    except Refused:
        pass
    total = sum(r["clauses"] for r in rows)
    res = {"spec": str(spec), "requirements": len(rows), "clauses": total,
           "tested_clauses": total - sum(len(r["untested"]) for r in rows), "gaps": gaps}
    if a.by_cost:
        res["by_cost"] = sorted(({"id": r["id"], "tokens": r["tokens"], "changes": r["changes"], "ledger": r["ledger"]}
                                 for r in rows if r["tokens"]), key=lambda r: -r["tokens"])[:a.by_cost]
    if not a.gaps and not a.by_cost:
        res["rows"] = rows
    out(res)


# ---------------------------------------------------------------------------
# plan: the open queue in waves
# ---------------------------------------------------------------------------

def cmd_plan(a) -> None:
    proj = L.find_project()
    iss = {i["id"]: i for i in sio_json("issues", "list", "--project", str(proj), "--state", "open").get("issues") or []}
    deps = {n: {int(d) for d in (i.get("depends_on") or []) if str(d).isdigit() and int(d) in iss} for n, i in iss.items()}
    external = {n: [str(d) for d in (i.get("depends_on") or []) if "#" in str(d)] for n, i in iss.items()}
    waves, done, left = [], set(), set(iss)
    key = lambda n: (PRIORITY.get(iss[n].get("priority"), 4), n)
    while left:
        wave = sorted((n for n in left if deps[n] <= done), key=key)
        if not wave:
            break
        waves.append([{"id": n, "title": iss[n]["title"], "type": iss[n]["type"], "label": iss[n]["lifecycle"],
                       "priority": iss[n].get("priority"), "waits_on": external[n] or None} for n in wave])
        done |= set(wave)
        left -= set(wave)
    nxt = [x["id"] for x in (waves[0] if waves else []) if x["label"] in ("ready", "diagnosed")]
    out({"waves": waves, "cycle_or_blocked_by_cycle": sorted(left), "next": nxt,
         "held": [e.get("issue") for e in (sio_json("issues", "queue", "--project", str(proj), "--state", "active").get("entries") or [])]})


# ---------------------------------------------------------------------------
# config: ~/.claude/specitout.json
# ---------------------------------------------------------------------------

MODEL_ALIASES = ("opus", "sonnet", "haiku", "fable")      # what the Agent tool's `model` takes


def cfg_path() -> Path:
    return Path.home() / ".claude" / "specitout.json"


def cmd_config(a) -> None:
    import delegate
    p = cfg_path()
    try:
        cfg = json.loads(p.read_text()) if p.exists() else {}
    except ValueError as e:
        raise Refused(f"{p} is not valid JSON: {e}")
    if a.op == "show":
        out({"file": str(p), "exists": p.exists(), "vault": cfg.get("vault"),
             "delegation": {f: delegate.who(f)[0] for f in delegate.FUNCTIONS},   # the effective setting: configured, null or default
             "models": cfg.get("models") or {},
             "pricing": sorted((cfg.get("pricing") or {})), "harnesses": sorted(cfg.get("harnesses") or {})})
    elif a.op == "check":
        probs = []
        if cfg.get("vault") and not Path(os.path.expanduser(cfg["vault"])).is_dir():
            probs.append(f"vault {cfg['vault']} is not a directory")
        for f, d in (cfg.get("delegation") or {}).items():
            if f not in delegate.FUNCTIONS:
                probs.append(f"delegation.{f}: unknown function ({', '.join(delegate.FUNCTIONS)})")
            elif d is not None and (not isinstance(d, dict) or d.get("harness") not in delegate.DEFAULTS or not d.get("model")):
                probs.append(f"delegation.{f}: needs {{harness: claude|qwen|opencode, model}} or null")
        for ag, mv in (cfg.get("models") or {}).items():
            if not (delegate.ROOT / "agents" / f"{ag}.md").exists():
                probs.append(f"models.{ag}: no agent named {ag}")
            elif mv is not None and mv not in MODEL_ALIASES:
                probs.append(f"models.{ag}: {mv!r} is not one of the aliases {', '.join(MODEL_ALIASES)}")
        for m, pr in (cfg.get("pricing") or {}).items():
            bad = [k for k in ("input", "output", "cache_read", "cache_write") if not isinstance((pr or {}).get(k), (int, float))]
            if bad:
                probs.append(f"pricing.{m}: {', '.join(bad)} must be numbers (USD per million tokens)")
        cm = Path.home() / ".claude" / "CLAUDE.md"
        block = (ROOT / "templates" / "global-claude-md.md")
        txt = cm.read_text() if cm.exists() else ""
        if "<!-- specitout:vault-policy:begin -->" not in txt:
            probs.append(f"the managed context block is missing from {cm}: scripts/check_setup.sh --repair")
        elif block.exists() and block.read_text().strip() not in txt:
            probs.append(f"the managed context block in {cm} differs from templates/global-claude-md.md")
        out({"file": str(p), "ok": not probs, "problems": probs})
    elif a.op == "set":
        if not a.key or a.value is None:
            raise Refused("set needs KEY and VALUE (JSON), e.g. delegation.summarize '{\"harness\":\"qwen\",\"model\":\"m\"}'")
        try:
            val = json.loads(a.value)
        except ValueError:
            val = a.value
        top, _, sub = a.key.partition(".")
        if top not in ("vault", "db", "delegation", "models", "pricing", "harnesses", "readOnlyPrefixes", "exclude"):
            raise Refused(f"{top}: not a key sio config sets")
        if top == "delegation" and sub not in delegate.FUNCTIONS:
            raise Refused(f"delegation.{sub}: unknown function")
        if top == "models" and not (delegate.ROOT / "agents" / f"{sub}.md").exists():
            raise Refused(f"models.{sub}: no agent named {sub}")
        if top == "models" and sub and val is not None and val not in MODEL_ALIASES:
            raise Refused(f"models.{sub}: {val!r} is not null or one of the aliases {', '.join(MODEL_ALIASES)}")
        new = json.loads(json.dumps(cfg))
        if sub:
            new.setdefault(top, {})[sub] = val
        else:
            new[top] = val
        if a.apply:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(new, indent=2) + "\n")
        out({"dry_run": not a.apply, "key": a.key, "before": (cfg.get(top) or {}).get(sub) if sub else cfg.get(top), "after": val})


def main() -> int:
    ap = argparse.ArgumentParser(prog="sio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("items"); s.add_argument("op", choices=["add", "result", "status", "accept"])
    s.add_argument("item", nargs="?"); s.add_argument("--work-item"); s.add_argument("--issue", type=int)
    s.add_argument("--kind", choices=["verify", "accept"]); s.add_argument("--ref", action="append")
    s.add_argument("--title"); s.add_argument("--steps"); s.add_argument("--expected"); s.add_argument("--manual-why")
    s.add_argument("--replaces"); s.add_argument("--outcome", choices=["pass", "fail", "skip"]); s.add_argument("--observed")
    s.add_argument("--bug", action="store_true")
    s = sub.add_parser("correct"); s.add_argument("op", choices=["file", "status"]); s.add_argument("bug", nargs="?", type=int)
    s.add_argument("--layer", choices=list(LAYER)); s.add_argument("--title"); s.add_argument("--body")
    s.add_argument("--run"); s.add_argument("--release", action="store_true")
    s = sub.add_parser("release"); s.add_argument("op", choices=["check", "record"]); s.add_argument("version", nargs="?")
    s.add_argument("--since"); s.add_argument("--severity", choices=["critical", "high", "medium", "low"], default="high")
    s.add_argument("--notes-file"); s.add_argument("--go-by"); s.add_argument("--tag", action="store_true"); s.add_argument("--override")
    s = sub.add_parser("coverage"); s.add_argument("--gaps", action="store_true"); s.add_argument("--area")
    s.add_argument("--by-cost", type=int, metavar="N")
    sub.add_parser("plan")
    s = sub.add_parser("config"); s.add_argument("op", choices=["show", "check", "set"]); s.add_argument("key", nargs="?")
    s.add_argument("value", nargs="?"); s.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    try:
        {"items": cmd_items, "correct": cmd_correct, "release": cmd_release, "coverage": cmd_coverage,
         "plan": cmd_plan, "config": cmd_config}[a.cmd](a)
    except OSError as e:
        print(json.dumps({"error": str(e)}))
        return 1
    except (Refused, SystemExit) as e:
        if isinstance(e, SystemExit) and (e.code is None or isinstance(e.code, int)):
            raise
        print(json.dumps({"error": str(e) if isinstance(e, Refused) else str(e.code)}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
