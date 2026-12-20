"""`vio graduate`: readiness check, freeze and the SpecItOut repositories a prototype graduates to."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

from vibe_common import (ROOT, Proto, Refusal, Usage, client, dirty, docs_tool, find_proto, git, run, source_record)
from vibe_health import cmd_health


def readiness(proto: Proto, run_tests: bool) -> list[dict]:
    checks = []

    def add(name: str, ok: bool | None, detail="") -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    add("main worktree clean", not dirty(proto.main) or all(ln[3:].startswith(".specitout/run.json") for ln in dirty(proto.main)),
        "commit or discard first (vio commit)")
    add("docs worktree clean", not dirty(proto.docs), "commit with vio commit")
    chk = docs_tool(proto.docs, "check")
    add("vio-docs check (every tier, requires acyclic)", chk.returncode == 0,
        "; ".join(ln.strip() for ln in chk.stdout.splitlines() if "FAIL" in ln)[:600])
    sus = docs_tool(proto.docs, "suspects")
    m = re.search(r"#\s*(\d+) suspect", sus.stdout)
    add("no suspect citations", bool(m) and m.group(1) == "0", sus.stdout.strip().splitlines()[-1] if sus.stdout.strip() else "")
    drafts = sorted(p.parent.name for t in proto.item_tiers for p in (proto.docs / t).rglob(".draft"))
    add("no open drafts", not drafts, ", ".join(drafts))
    feats = [p.parent for p in (proto.docs / "definition").rglob("requirement.md") if ".draft" not in p.parts]
    no_ac = sorted(f.name for f in feats if not re.search(r"^AC\d+:", f.joinpath("requirement.md").read_text(), re.M))
    add("every feature has acceptance criteria", not no_ac and bool(feats),
        ", ".join(no_ac) or ("" if feats else "no features defined"))
    reqs = [p.parent for p in (proto.docs / "specification" / "requirements").rglob("requirement.md") if ".draft" not in p.parts] \
        if (proto.docs / "specification" / "requirements").exists() else []
    no_tc = sorted(r.name for r in reqs if not list(r.glob("TC-*.md")))
    add("every requirement has a test case", not no_tc and bool(reqs), ", ".join(no_tc) or ("" if reqs else "no requirements"))
    if "design" in proto.item_tiers:
        cov = docs_tool(proto.docs, "coverage", "--tier", "design")
        warns = [ln.strip() for ln in cov.stdout.splitlines()
                 if ln.strip() and not re.sub(r"^warn \[\w+\] ", "", ln.strip()).startswith(("maturity:", "mockups:", "#")) and "coverage warning" not in ln and ln.strip() != "design:"]
        add("design coverage (features served, screens reached, use cases complete)", cov.returncode == 0 and not warns,
            "; ".join(warns[:8]) or (cov.stderr.strip()[-200:] if cov.returncode else ""))
    pages = [p for p in (proto.docs / "implementation" / "narrative").rglob("*.md")]
    add("implementation site has module pages", len(pages) > 2, f"{len(pages)} page(s)")
    led = docs_tool(proto.docs, "ledger", "status", "--pending")
    pend = [ln for ln in led.stdout.splitlines() if ln.strip() and not ln.startswith("#")]
    add("ledger: nothing pending", led.returncode == 0 and not pend, "; ".join(pend[:6]) or (led.stderr.strip()[-200:] if led.returncode else ""))
    ok, lst = client("issues", "list", "--project", str(proto.main), "--label", "needs-clarification")
    add("no open clarification questions", (len(lst.get("issues") or []) == 0) if ok else None,
        "" if ok else f"issue client unavailable: {lst.get('error')}")
    h = cmd_health(argparse.Namespace(run_tests=run_tests, mark_audit=False))
    add("health not red", h["status"] != "red", h["advice"])
    if run_tests:
        add("tests pass", (h["tests"].get("run") or {}).get("passed"), (h["tests"].get("run") or {}).get("command") or "no test command")
    return checks


def freeze_tags(proto: Proto) -> tuple[str, str]:
    v = proto.version("definition") or "0.0.0"
    return f"proto-v{v}", f"proto-v{v}-docs"


def tag_exists(repo: Path, tag: str) -> bool:
    return run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"], repo, check=False).returncode == 0


def cmd_graduate(a) -> dict:
    proto = find_proto()
    if a.check:
        checks = readiness(proto, a.run_tests)
        failing = [c["name"] for c in checks if c["ok"] is False]
        return {"project": proto.name, "ready": not failing, "checks": checks, "failing": failing,
                "next": "fix each failing point, or record it as a known gap (graduation policy), then --freeze"}
    if a.freeze:
        main_tag, docs_tag = freeze_tags(proto)
        problems = []
        if [ln for ln in dirty(proto.main) if not ln[3:].startswith(".specitout/run.json")] or dirty(proto.docs):
            problems.append("a worktree has uncommitted changes")
        for t in (main_tag, docs_tag):
            if tag_exists(proto.main, t):
                problems.append(f"tag {t} exists")
        st = proto.run_state()
        if st.get("state") in ("playing", "pausing"):
            problems.append("the queue is running — `vio run stop` first")
        issues_tag = f"{main_tag}-issues"
        has_issues = run(["git", "rev-parse", "--verify", "--quiet", "refs/heads/issues"], proto.main, check=False).returncode == 0
        tags = {main_tag: "main", docs_tag: proto.branch, **({issues_tag: "issues"} if has_issues else {})}
        if has_issues and tag_exists(proto.main, issues_tag):
            problems.append(f"tag {issues_tag} exists")
        plan = {"tags": tags, **proto.versions(), "known_gaps": a.known_gap or []}
        if problems:
            raise Refusal("cannot freeze: " + "; ".join(problems))
        if not a.apply:
            return {"dry_run": True, **plan, "next": "rerun with --apply"}
        git(proto.main, "tag", "-a", main_tag, "-m", f"{proto.name} prototype frozen (definition {plan['definition']})", "main")
        git(proto.main, "tag", "-a", docs_tag, "-m", f"{proto.name} prototype documents frozen", proto.branch)
        if has_issues:
            git(proto.main, "tag", "-a", issues_tag, "-m", f"{proto.name} prototype issues frozen", "issues")
        # the evidence the production project's promotion analysis reads (SpecItOut `sio proto evidence`)
        h = cmd_health(argparse.Namespace(run_tests=False, mark_audit=False))
        health = {k: h.get(k) for k in ("status", "advice", "churn_hot", "large_files", "duplicate_blocks", "todo",
                                        "unstable_items", "since_refactor", "uncited_files", "suspects")}
        health["tests"] = {k: h["tests"].get(k) for k in ("files", "source_files", "ratio")}
        st["frozen"] = {"tag": main_tag, "docs_tag": docs_tag, "at": dt.datetime.now().isoformat(timespec="seconds"),
                        **({"issues_tag": issues_tag} if has_issues else {}), **proto.versions(),
                        "known_gaps": a.known_gap or [], "health": health}
        st["state"] = "stopped"
        proto.save_run(st)
        return {"frozen": True, **plan}
    # --to
    if not (a.to and a.name and a.layout):
        raise Usage("--to needs --name and --layout federated|consolidated|standalone")
    frozen = proto.run_state().get("frozen")
    if not frozen or not tag_exists(proto.main, frozen["tag"]):
        raise Refusal("freeze the prototype first: vio graduate --freeze --apply")
    life = [sys.executable, str(ROOT / "scripts" / "lifecycle.py"), "init", "--name", a.name, "--layout", a.layout,
            "--dir", a.to, "--design", "yes" if frozen.get("design") else "no"]
    for flag in ("impl_kind", "lang", "platform", "framework", "targets", "deps", "template"):
        v = getattr(a, flag, None)
        if v:
            life += [f"--{flag.replace('_', '-')}", v]
    sys.path.insert(0, str(ROOT / "scripts"))
    import lifecycle
    base = Path(a.to).expanduser().resolve()
    where = {t: Path(v.format(d=base, n=a.name)) for t, v in lifecycle.LAYOUTS[a.layout].items()
             if t != "design" or frozen.get("design")}
    sources = {
        "SRC-1": (f"Prototype {proto.name}: definition at {frozen['docs_tag']}",
                  f"Repository: {proto.main}\nBranch: {proto.branch} · tag {frozen['docs_tag']} · path definition/ "
                  f"(definition {frozen.get('definition')})\nCited as Proto:F-n@{frozen.get('definition')}. Evidence, not a design to copy."),
        "SRC-2": (f"Prototype {proto.name}: specification at {frozen['docs_tag']}",
                  f"Repository: {proto.main}\nBranch: {proto.branch} · tag {frozen['docs_tag']} · path specification/ "
                  f"(specification {frozen.get('specification')})\nCited as Proto:R-…@{frozen.get('specification')}."),
        "SRC-3": (f"Prototype {proto.name}: implementation site and code at {frozen['tag']}",
                  f"Repository: {proto.main}\nCode: main · tag {frozen['tag']}\nSite: {proto.branch} · tag "
                  f"{frozen['docs_tag']} · path implementation/\nThe prototype's tests are an oracle for kept behaviour."),
    }
    if frozen.get("design"):
        sources["SRC-4"] = (f"Prototype {proto.name}: design at {frozen['docs_tag']}",
                            f"Repository: {proto.main}\nBranch: {proto.branch} · tag {frozen['docs_tag']} · path design/ "
                            f"(design {frozen['design']})\nCited as Proto:UC-…@{frozen['design']}, Proto:SCR-…@{frozen['design']}. "
                            "Use cases, flows and screens as the prototype was used; evidence, not a design to copy.")
    refs = lambda repo: {"name": "Proto", "repository": os.path.relpath(proto.main, repo), "tag": frozen["tag"],
                         "docs": os.path.relpath(proto.docs, repo), "docs_tag": frozen["docs_tag"],
                         "spec": os.path.relpath(proto.docs / "docs" / "specification", repo),
                         "version": frozen.get("specification"), "definition_version": frozen.get("definition"),
                         **({"design_version": frozen["design"]} if frozen.get("design") else {})}
    plan = {"layout": a.layout, "repositories": {t: str(p) for t, p in where.items()},
            "reference": refs(where["implementation"]), "sources": {k: v[0] for k, v in sources.items()},
            "plugin": "specitout@specitout-plugins enabled in each new repository"}
    r = run(life + (["--apply"] if a.apply else []), check=False)
    try:
        life_out = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise Refusal(f"SpecItOut init failed: {(r.stderr or r.stdout).strip()[-500:]}")
    if r.returncode:
        raise Refusal(f"SpecItOut init failed: {(r.stderr or r.stdout).strip()[-500:]}")
    if not a.apply:
        return {"dry_run": True, **plan, "specitout_init": life_out, "next": "rerun with --apply"}
    for repo in sorted(set(where.values())):
        mp = repo / ".specitout" / "sdd.json"
        if mp.exists():
            m = json.loads(mp.read_text())
            m["references"] = [x for x in m.get("references") or [] if x.get("name") != "Proto"] + [refs(repo)]
            m["graduated_from"] = {"prototype": proto.name, "tag": frozen["tag"], "docs_tag": frozen["docs_tag"],
                                   **({"issues_tag": frozen["issues_tag"]} if frozen.get("issues_tag") else {}),
                                   "known_gaps": frozen.get("known_gaps") or [], "health": frozen.get("health")}
            m.setdefault("review", {})["preset"] = "fast-track"      # review-policy: a production rebuild
            mp.write_text(json.dumps(m, indent=2) + "\n")
        sp = repo / ".claude" / "settings.json"
        s = json.loads(sp.read_text()) if sp.exists() else {}
        s.setdefault("enabledPlugins", {})["specitout@specitout-plugins"] = True
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps(s, indent=2) + "\n")
    srcdir = where["definition"] / "definition" / "sources"
    srcdir.mkdir(parents=True, exist_ok=True)
    written = []
    for k, (title, text) in sources.items():
        n = int(k.split("-")[1])
        p = srcdir / f"{k}.md"
        if p.exists():
            raise Refusal(f"{p} exists — the new definition already has sources; nothing more written")
        p.write_text(source_record(n, title, text))
        written.append(str(p))
    return {"applied": True, **plan, "sources_written": written, "specitout_init": life_out,
            "next": "open the new definition project with the specitout plugin and run its sdd-adopt-prototype skill "
                    "(sio proto status, then prototype-analyst)"}
