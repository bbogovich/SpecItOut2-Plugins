"""lifecycle_change — `sio change`, `handoff` and `reconcile` (P60, P61, P68, P79): drafts and records, the approval gate
(change_gate, pending_tiers) and the downstream intake. Split out of lifecycle.py, which re-exports every name here."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

from lifecycle import TT, docs, docs_root, env, find_project, is_prototype, run, sio  # the helpers stay in lifecycle.py
from lifecycle_init import DOC_TIERS, SRC_DIR


def drafts(proj: Path) -> list[Path]:
    return sorted(p.parent for p in proj.rglob(".draft") if p.is_dir() and "docs" not in p.parts)


GATE_RANK = {"none": 0, "auto": 1, "required": 2}
GATE_KEY = {"definition": "define", "design": "design", "specification": "specify"}
ITEM_FILES = ("requirement.md", "element.md", "entity.md", "decision.md", "design.md", "view.md")


def pending_tiers(e: dict) -> set | None:
    """The tiers holding a pending record or a new (draft) item, or None when that cannot be told: an item
    outside every tier's source, or no pending item at all (R-LIFE-012 C2)."""
    roots = {}
    for name, t in e["tiers"].items():
        src = t.get("source") or SRC_DIR.get(name)
        if name in GATE_KEY and src:
            roots[name] = Path(t["repository"]) / src
    found, seen = set(), False
    for repo in {Path(t["repository"]) for t in e["tiers"].values()}:
        for dp, dns, fns in os.walk(repo):
            dns[:] = [d for d in dns if d not in (".git", ".draft", "docs", "node_modules", "__pycache__")]
            for fn in fns:
                f = Path(dp) / fn
                if fn.startswith("CR-") and fn.endswith(".md"):
                    pending = "version: pending" in f.read_text()[:400]
                else:
                    pending = fn in ITEM_FILES and re.search(r"^status:\s*draft\s*$", f.read_text()[:1500], re.M)
                if not pending:
                    continue
                seen = True
                tier = next((n for n, r in roots.items() if f.is_relative_to(r)), None)
                if tier is None:
                    return None
                found.add(tier)
    return found if seen else None


def change_gate(e: dict) -> str:
    """The review policy `change apply` holds: for each pending tier its `review` key (define, design, specify),
    else `default`, else the preset's (auto for full-automatic and prototype, required otherwise); the strictest
    wins. A value this does not know, and a change whose tier cannot be determined, count as required."""
    rv = e.get("review") or {}
    if not isinstance(rv, dict):
        return "required"
    tiers = pending_tiers(e)
    if not tiers:
        return "required"
    base = rv.get("default", "auto" if rv.get("preset") in ("full-automatic", "prototype") else "required")
    gates = []
    for t in tiers:
        g = rv.get(GATE_KEY[t], base)
        gates.append(g if isinstance(g, str) and g in GATE_RANK else "required")
    return max(gates, key=GATE_RANK.__getitem__)


def cmd_change(a) -> None:
    code = find_project()
    proj = docs_root(code)           # the documents: the project itself, or a prototype's docs worktree
    if a.op == "start":
        if is_prototype(code):
            # a prototype commits on main and docs directly (vio commit); no change branch in either worktree
            out = {"branch": None, "docs": str(proj), "drafts": [], "new": []}
        else:
            br = f"change/{a.issue}"
            cur = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=proj).strip()
            if cur != br:
                exists = run(["git", "branch", "--list", br], cwd=proj).strip()
                run(["git", "checkout", "-q", br] if exists else ["git", "checkout", "-q", "-b", br], cwd=proj)
            out = {"branch": br, "drafts": [], "new": []}
        for iid in a.ids:
            r = subprocess.run([*TT, "--root", str(proj), "draft", iid], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"draft {iid} failed: {(r.stderr or r.stdout).strip()}")
            out["drafts"].append(r.stdout.strip() or f"{iid}: already drafted")
        for spec in a.new or []:
            iid, rest = spec.split("=", 1)
            coll, page, slot, title = (rest.split(":", 3) + ["", "", "", ""])[:4]
            args = ["new", iid, "--title", title or iid, "--collection", coll]
            if page:
                args += ["--page", page, "--slot", slot or "main"]
            out["new"].append(docs(proj, *args).strip())
        print(json.dumps(out, indent=1))
    elif a.op == "record":
        done = []
        for folder in drafts(proj):
            done.append(docs(proj, "record", folder.name, "--kind", a.kind, "--summary", a.summary,
                           "--issue", f"#{a.issue}").strip())
        print(json.dumps({"recorded": done}, indent=1))
    elif a.op == "drafts":
        # Drafts nobody started here: edits made in MockItOut or ArchItOut arrive as `.draft/` folders.
        cur = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=proj, check=False).strip()
        found = []
        for item in drafts(proj):
            dr = item / ".draft"
            changed = sorted(f.relative_to(dr).as_posix() for f in dr.rglob("*") if f.is_file()
                             and (not (item / f.relative_to(dr)).exists()
                                  or (item / f.relative_to(dr)).read_bytes() != f.read_bytes()))
            found.append({"id": item.name, "path": str(item.relative_to(proj)), "changed": changed})
        adopted = cur.startswith("change/")
        print(json.dumps({"branch": cur, "adopted": adopted, "drafts": found,
                          "next": None if adopted or not found else
                          "adopt under an issue: sio change start <issue> <IDs…> (drafts are kept), then review and record"}, indent=1))
    elif a.op == "validate":
        docs(proj, "build", check=False)          # the compiled site is part of the change
        res = {"open_drafts": [str(p.relative_to(proj)) for p in drafts(proj)],
               "check": docs(proj, "check", check=False).strip().splitlines(),
               "suspects": docs(proj, "suspects", check=False).strip().splitlines()}
        pend = [p.relative_to(proj).as_posix() for p in proj.rglob("CR-*.md") if "version: pending" in p.read_text()[:400]]
        res["pending_records"] = sorted(pend)
        res["ok"] = not res["open_drafts"] and all("FAIL" not in ln for ln in res["check"])
        print(json.dumps(res, indent=1))
    elif a.op == "apply":
        e = env(code)
        if drafts(proj):
            raise SystemExit("open drafts remain — record or discard them first (sio change validate)")
        policy = "auto" if "prototype" in e["kind"] else change_gate(e)       # a prototype has no gates
        if policy not in ("none", "auto"):
            shown = sio("issues", "show", str(a.issue), "--project", str(code))
            labels = (shown.get("issue") or shown).get("labels") or []
            if "approved" not in labels:
                raise SystemExit(f"#{a.issue} is not approved — a person applies `approved`; nothing released")
        ver = " · ".join(docs(proj, "release", "--pending", "--bump", a.bump, "--summary", a.summary,
                              "--issues", f"#{a.issue}").split("\n")).strip(" ·")
        docs(proj, "build")
        chk = docs(proj, "check", check=False)
        if "FAIL" in chk:
            raise SystemExit(f"released {ver} but check failed:\n{chk}")
        result = {"version": ver, "check": "OK"}
        if not a.no_git:
            run(["git", "add", "-A", "."], cwd=proj)
            subject = a.summary if f"#{a.issue}" in a.summary else f"{a.summary} (#{a.issue})"
            run(["git", "commit", "-q", "-m", f"{e['project']} {ver}: {subject}\n\nChange: #{a.issue}"], cwd=proj)
            br = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=proj).strip()
            if br.startswith("change/"):
                main = "main"
                run(["git", "checkout", "-q", main], cwd=proj)
                run(["git", "merge", "-q", "--no-ff", br, "-m", f"Merge {br}: {ver}"], cwd=proj)
                run(["git", "tag", "-f", br.replace("/", "-")], cwd=proj)
                run(["git", "branch", "-q", "-d", br], cwd=proj)
            result["git"] = "committed and merged"
        sio("issues", "label", str(a.issue), "--set", "applied", "--project", str(code), check=False)
        sio("issues", "close", str(a.issue), "--reason", "completed", "--project", str(code), check=False)
        result["next"] = "hand off downstream: sio handoff --to <downstream project>"
        print(json.dumps(result, indent=1))


# ---------------------------------------------------------------------------
# handoff (push, P60) and reconcile (pull, safety check)
# ---------------------------------------------------------------------------

def changed_items(upstream: Path, frm: str, to: str, tier: str | None = None) -> list[tuple[str, str]]:
    out = docs(upstream, "changes", frm, to, *(["--tier", tier] if tier else []))
    items, cur, buf = [], None, []
    for ln in out.splitlines():
        if ln.startswith("## "):
            if cur:
                items.append((cur, "\n".join(buf)))
            cur, buf = ln[3:].split(" · ")[0], [ln]
        elif cur and not ln.startswith("# "):
            buf.append(ln)
    if cur:
        items.append((cur, "\n".join(buf)))
    return items


def downstream_type(down_env: dict) -> str:
    kinds = down_env["kind"]
    return "spec-sync" if "implementation" in kinds or "prototype" in kinds else "requirement"


def docs_tier_name(tier: str) -> str:
    """The manifest's tier name as sio-docs names it in docs.json."""
    return "spec" if tier == "specification" else tier


def no_ui(upstream: Path, e: dict, iid: str) -> bool:
    """A definition feature that says `design: none — <reason>` gets no design issue (P79 §16)."""
    t = e["tiers"].get("definition") or {}
    if not t.get("source"):
        return False
    base = iid.split(".")[0]
    for f in (Path(t["repository"]) / t["source"]).glob(f"**/{base}/*.md"):
        if ".draft" not in f.parts and re.search(r"^design:\s*none\b", f.read_text()[:2000], re.M):
            return True
    return False


def file_intake(down: Path, upstream: Path, frm: str, to: str, apply: bool, tier: str | None = None) -> None:
    """Changed items of `tier` (default: the project's) become intake issues downstream. Handing off the
    definition to a project with a design tier files a `design` issue per item with a UI, and the
    specification's requirement issue then depends on it (P79 D78)."""
    ue, de = env(upstream), env(down)
    up_name = ue["project"]
    dk = de["kind"]
    targets = []
    if tier == "definition" and "design" in dk:
        targets.append("design")
    if tier in ("definition", "design") and "specification" in dk:
        targets.append("specification")
    if not targets:
        targets = [downstream_type(de)]
    planned = []
    sus = {}
    if "design" in targets and (down / ".specitout" / "docs.json").exists():
        try:                       # the design items each change makes suspect (P79 phase 2 pins)
            for x in json.loads(docs(down, "suspects", "--json", "--tier", "design", check=False) or "{}").get("suspects", []):
                sus.setdefault(x["target"], []).append(x)
        except json.JSONDecodeError:
            pass
    for iid, ops in changed_items(upstream, frm, to, docs_tier_name(tier) if tier else None):
        body = f"Upstream. {up_name}@{to} · {iid} (since {frm})\n\n```\n{ops}\n```\n"
        for target in targets:
            if target == "design" and no_ui(upstream, ue, iid):
                continue
            if target == "design" and sus.get(iid):
                body_d = body + "\nDesign items to revisit (`sio-docs suspects`):\n" + "".join(
                    f"- {x['item']} {x['key']} {x['cites']}" + (f" — affects {' '.join(x['parts'])}" if x["parts"] else "") + "\n"
                    for x in sus[iid])
                itype = "design"
                planned.append({"title": f"{iid}: upstream change in {up_name} {to} (design)", "type": itype,
                                "spec-ref": iid, "body": body_d, "after_design": False})
                continue
            itype = {"design": "design", "specification": "requirement"}.get(target, target)
            planned.append({"title": f"{iid}: upstream change in {up_name} {to}" + (" (design)" if target == "design" else ""),
                            "type": itype, "spec-ref": iid, "body": body, "after_design": target == "specification"})
    if not apply:
        print(json.dumps({"dry_run": True, "to": str(down), "tier": tier, "targets": targets,
                          "issues": [{k: v for k, v in p.items() if k != "after_design"} for p in planned]}, indent=1))
        return
    made, design_of = [], {}
    for p in planned:
        args = ["issues", "create", "--project", str(down), "--title", p["title"], "--type", p["type"],
                "--spec-ref", p["spec-ref"], "--spec-version", to, "--body", p["body"]]
        if p["after_design"] and p["spec-ref"] in design_of:
            args += ["--depends-on", design_of[p["spec-ref"]]]
        r = sio(*args)
        made.append(r)
        n = (r.get("created") or {}).get("id")
        if p["type"] == "design" and n:
            design_of[p["spec-ref"]] = str(n)          # both issues are in `down`
    print(json.dumps({"created": made}, indent=1))


def cmd_handoff(a) -> None:
    up = find_project()
    e = env(up)
    here = [n for n in DOC_TIERS if n in e["tiers"] and Path(e["tiers"][n]["repository"]) == up and e["tiers"][n].get("version")]
    tier = a.tier or (here[0] if here else None)
    if not tier or tier not in here:
        raise SystemExit("this project has no tier with a VERSION to hand off" if not here else
                         f"--tier {a.tier}: this project holds {', '.join(here)}")
    file_intake(Path(a.to).resolve(), up, a.frm or "0.0.0", e["tiers"][tier]["version"], a.file, tier)


def cmd_reconcile(a) -> None:
    down = find_project()
    e = env(down)
    up = e.get("upstream") or {}
    if not up:
        raise SystemExit("no upstream declared in the manifest")
    name, cfg = next(iter(up.items()))
    upstream = (down / cfg["repository"]).resolve()
    pin = cfg.get("pin") or e.get("pin") or "0.0.0"
    current = env(upstream)["tiers"]
    cur_ver = next((t["version"] for t in current.values() if t.get("version")), None)
    if not cur_ver or cur_ver == pin:
        print(json.dumps({"upstream": name, "pin": pin, "current": cur_ver, "behind": False}))
        return
    file_intake(down, upstream, pin, cur_ver, a.file)
