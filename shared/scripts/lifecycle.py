#!/usr/bin/env python3
"""sio lifecycle actions — the SpecItOut lifecycle steps that more than one skill or agent performs.

Skills and agents call these instead of spelling the steps out, so every caller does the
same thing the same way, and none of it costs context to describe.

    sio env                                         the project: kind, tiers, pins, upstream (JSON)
    sio init --name X --layout federated|consolidated|standalone --dir D [--impl P] [--design auto|yes|no] [--apply]
             [--impl-kind app|library|cli|service|other --lang L --platform P,.. --framework F --targets T,..
              --deps a,b --template ID --bundle-prefix com.acme --no-scaffold]   the implementation tier (P75)
    sio templates list | show ID | match --kind K [--platform P,..] [--framework F] [--language L]
                                                       P66: place every tier (dry run unless --apply)
    sio context ISSUE                               one issue's bundle: the issue, its cited items at the pin, lenses
    sio change start ISSUE ID... [--new ID=collection:page:slot:title ...]
    sio change record N --kind K --summary S        record every drafted item for issue N
    sio change validate                             check, open drafts, pending records, suspects
    sio change apply N --bump B --summary S [--no-git]
                                                       release an approved change set (P61 + P68)
    sio handoff --to PATH [--from V] [--tier T]     push changed items downstream as intake issues (P60); the
                                                    definition into a design tier as `design` issues (P79)
    sio reconcile [--file]                          what moved upstream since this project's pin
    sio source add --title T (--text Q | --file F)  a verbatim source record SRC-n (P44, P65)
    sio source ingest --file F [--file F ...] [--title T] [--issue N]
                                                    an ingest batch ING-n: one SRC-n per document (text from md, txt,
                                                    docx, pptx; other formats kept as an asset the agent reads)
    sio change drafts                               open drafts and what they change (MockItOut/ArchItOut hand-offs)
    sio items | correct | release | coverage | plan | config      the stage steps (scripts/stages.py)

Every command prints JSON or plain text an agent can read without parsing prose; nothing is
written without an explicit flag where the step is irreversible (init, handoff, reconcile).
Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TT = [sys.executable, str(ROOT / "lib" / "sio_docs.py")]
SIO = [str(ROOT / "bin" / "sio")]          # issue client calls pass through the dispatcher
TEMPLATES = ROOT / "templates"


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"{' '.join(cmd[:4])}…: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def docs(proj: Path, *args: str, check: bool = True) -> str:
    return run([*TT, "--root", str(proj), *args], check=check)


def sio(*args: str, check: bool = True) -> dict:
    out = run([*SIO, *args], check=check)
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"raw": out}


# ---------------------------------------------------------------------------
# env
# ---------------------------------------------------------------------------

def find_project(start: Path | None = None) -> Path:
    p = (start or Path.cwd()).resolve()
    for d in [p, *p.parents]:
        if (d / ".specitout" / "sdd.json").exists():
            return d
        if (d / ".specitout" / "docs.json").exists():
            # a prototype's docs worktree: the project is the main worktree of the same repository
            r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=d,
                               capture_output=True, text=True)
            main = Path(r.stdout.strip()).parent if r.returncode == 0 and r.stdout.strip() else None
            if main and (main / ".specitout" / "sdd.json").exists():
                return main
    raise SystemExit("not inside a SpecItOut project (no .specitout/sdd.json); run the sdd-init skill")


def env(proj: Path) -> dict:
    m = json.loads((proj / ".specitout" / "sdd.json").read_text())
    kinds = m.get("kind") if isinstance(m.get("kind"), list) else [m.get("kind")]
    out = {"root": str(proj), "project": m.get("project"), "kind": kinds, "tiers": {}, "forge": m.get("forge"),
           "review": m.get("review", {}), "upstream": m.get("upstream", {}), "pin": m.get("specVersion"),
           "actor": os.environ.get("SPECITOUT_ACTOR"), "tool": {"sio-docs": " ".join(TT), "sio": SIO[0]}}
    for name, t in (m.get("tiers") or {}).items():
        repo = (proj / t.get("repository", ".")).resolve()
        ver = repo / t["version"] if t.get("version") else None
        out["tiers"][name] = {"repository": str(repo), "source": t.get("source"),
                              "version": ver.read_text().strip() if ver and ver.exists() else t.get("pin"),
                              "docs": t.get("docs"), "docsPrefix": t.get("docsPrefix", "")}
    return out


# ---------------------------------------------------------------------------
# init (P66)
# ---------------------------------------------------------------------------

# P66 extended by P79: where each tier lives. `design` is dropped when the product has no UI.
LAYOUTS = {
    "federated":    {"definition": "{d}/{n}-Definition", "design": "{d}/{n}-Design",
                     "specification": "{d}/{n}-Specification", "implementation": "{d}/{n}"},
    "consolidated": {"definition": "{d}/{n}-Specification", "design": "{d}/{n}-Specification",
                     "specification": "{d}/{n}-Specification", "implementation": "{d}/{n}"},
    # a product too small for separate document repositories: every tier with the code, the standard process
    "standalone":   {"definition": "{d}/{n}", "design": "{d}/{n}", "specification": "{d}/{n}", "implementation": "{d}/{n}"},
}   # prototypes are VibeItOut's (`vio init --layout prototype` in that plugin, scripts/vibe.py)
SRC_DIR = {"definition": "definition", "design": "design", "specification": "spec"}
ALL_TIERS = ("definition", "design", "specification", "implementation")


def layout_where(a, base: Path) -> dict[str, Path]:
    """Where each tier lives: a named layout, or `custom` with one --group per repository
    (`--group definition,design --group specification,implementation`). A group holding the implementation is
    the product's repository (`<n>`); any other is named after its first tier (`<n>-Definition`)."""
    if a.layout != "custom":
        if getattr(a, "group", None):
            raise SystemExit("--group goes with --layout custom")
        return {t: Path(v.format(d=base, n=a.name)) for t, v in LAYOUTS[a.layout].items()}
    groups = [[x.strip() for x in g.split(",") if x.strip()] for g in a.group or []]
    flat = [t for g in groups for t in g]
    bad = [t for t in flat if t not in ALL_TIERS]
    if bad or not groups:
        raise SystemExit(f"--layout custom needs --group lists of {', '.join(ALL_TIERS)}" + (f"; unknown: {', '.join(bad)}" if bad else ""))
    if len(flat) != len(set(flat)):
        raise SystemExit("--group: a tier is in two groups")
    missing = [t for t in ALL_TIERS if t not in flat and not (t == "design" and getattr(a, "design_repo", None))
               and not (t == "design" and getattr(a, "design", "auto") == "no")]
    if missing:
        raise SystemExit(f"--group: no group holds {', '.join(missing)}")
    where = {}
    for g in groups:
        name = a.name if "implementation" in g else f"{a.name}-{TITLES.get(g[0], g[0].title())}"
        for t in g:
            where[t] = base / name
    return {t: where[t] for t in ALL_TIERS if t in where}
DOC_TIERS = ("definition", "design", "specification")
TITLES = {"definition": "Definition", "design": "Design", "specification": "Specification"}
DESIGN_PREFIXES = ["UC-", "FL-", "SCR-", "DLG-", "JR-", "APP-", "PAT-", "ST-", "UXR-", "TOK-", "CMP-", "LIB-", "UXD-", "UXQ-"]
NO_UI_KINDS = ("library", "cli", "service")


def wants_design(a) -> bool:
    return a.design == "yes" or (a.design == "auto" and getattr(a, "impl_kind", None) not in NO_UI_KINDS)


def tier_config(tier: str, name: str, prefix: str, where: dict, repo: Path) -> dict:
    """One tier's docs.json entry, for a repository that holds it."""
    cfg = json.loads((TEMPLATES / f"docs.{tier}.json").read_text())
    cfg["docs_prefix"] = prefix
    cfg["title"] = cfg["title"].replace("{{name}}", name)
    design = "design" in where
    if tier == "definition" and design:
        cfg["collections"].pop("design", None)      # P79 D70: screens and flows are the design tier's
    # P79 phase 2: each tier names the tiers it cites, in place or in their repository; items pin their versions
    ups = {"design": ["definition"], "specification": ["definition", "design"]}.get(tier, [])
    up_cfg = []
    for u in ups:
        if u not in where:
            continue
        up_cfg.append(u if where[u] == repo else {"tier": u, "repository": os.path.relpath(where[u], repo)})
    if up_cfg or tier == "design":
        cfg["upstream"] = up_cfg
    if tier == "specification" and design:
        cfg["external_prefixes"] = sorted(set(cfg.get("external_prefixes") or []) | set(DESIGN_PREFIXES))
    return cfg


def tier_files(tier: str, name: str, shared: bool) -> dict[str, str]:
    """Tier A skeleton for one tier, from templates/, with names filled in."""
    src = SRC_DIR[tier]
    prefix = f"{src}/" if shared else ""
    files = {}
    for p in sorted((TEMPLATES / tier).rglob("*")):
        rel = p.relative_to(TEMPLATES / tier).as_posix()
        # the design's render templates stay in the plugin; design/templates/ holds only a project's overrides
        if p.is_file() and p.name != ".DS_Store" and not (tier == "design" and rel.startswith("templates/")):
            files[f"{src}/{rel}"] = p.read_text().replace("{{name}}", name).replace("{{prefix}}", prefix)
    return files


PLATFORM_PROFILE = {"windows": ("impl-windows",), "macos": ("impl-macos",), "ios": ("impl-macos", "impl-mobile"),
                    "linux": ("impl-linux",), "android": ("impl-android", "impl-mobile"), "web": ("impl-web",)}
KIND_PROFILE = {"app": ("impl-app",), "library": ("impl-library",), "cli": ("impl-headless",),
                "service": ("impl-headless", "impl-server")}
FRAMEWORK_PROFILE = {"electron": ("impl-electron",), "positron": ("impl-positron",), "qt": ("impl-qt",),
                     "compose": ("impl-android",), "web-components": ("impl-web",), "angular": ("impl-web",),
                     "react": ("impl-web",), "nextjs": ("impl-web",), "macroquad": ("impl-game",), "bevy": ("impl-game",),
                     "axum": ("impl-server",), "aspnetcore": ("impl-server",)}
LANGUAGE_PROFILE = {"rust": ("impl-rust",), "go": ("impl-go",)}


def impl_plan(a, impl_repo: Path, spec_repo: Path) -> dict:
    """The implementation tier's bootstrap: template, profiles, manifest block, files, scaffold, docs worktree."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import templates as T
    plats = [x for x in (a.platform or "").split(",") if x]
    targets = [x for x in (a.targets or "").split(",") if x]
    tid = a.template or T.match(a.impl_kind, plats, a.framework, a.lang)[0][1]
    cat = T.catalogue()
    if tid not in cat:
        raise SystemExit(f"no template {tid!r}; see `sio templates list`")
    meta = cat[tid]
    profiles = list(meta.get("profiles") or ["impl-common"])
    lang = a.lang or meta.get("language") or ""
    extra = [*KIND_PROFILE.get(a.impl_kind, ()), *LANGUAGE_PROFILE.get(lang, ()),
             *(p for x in plats for p in PLATFORM_PROFILE.get(x, ())), *FRAMEWORK_PROFILE.get(a.framework or "", ())]
    if "tablet" in targets or "mobile" in targets:
        extra.append("impl-mobile")
    for x in extra:
        if x and x not in profiles:
            profiles.append(x)
    block = {"kind": a.impl_kind, "language": a.lang or meta.get("language"), "platforms": plats or meta.get("platforms"),
             "framework": a.framework or meta.get("framework"), "targets": targets or meta.get("targets"),
             "dependencies": [{"name": d, "evaluated": False} for d in (a.deps or "").split(",") if d],
             "template": tid, "profiles": profiles, "build": meta.get("build"), "test": meta.get("test"),
             "site": {"branch": "docs", "worktree": f"../{impl_repo.name}.docs"}}
    ctx = T.context(a.name, meta, {"kind": a.impl_kind, "language": block["language"], "platforms": block["platforms"],
                                   "targets": block["targets"], "framework": block["framework"], "profiles": profiles,
                                   "bundle_prefix": a.bundle_prefix})
    for k in ("build", "test"):
        block[k] = T.fill(meta[k], ctx) if meta.get(k) else None
    files = {**T.render(tid, ctx, "common"), **T.render(tid, ctx)}
    files[".gitignore"] = T.gitignore(meta, ctx)              # common defaults + the template's build outputs
    files[".claude/settings.json"] = T.settings(meta, ctx)    # shareable: plugin enabled, sio-* and build/test allowed
    # The manifest and the site config are template-driven, merged under the values init computes.
    manifest_base = json.loads(files.pop(".specitout/sdd.json", "{}"))
    docs_base = json.loads(files.pop(".specitout/docs.json", "{}"))
    site_dir = impl_repo.parent / f"{impl_repo.name}.docs"
    ledger = {"dir": os.path.relpath(site_dir / "docs" / "ledger", impl_repo), "site": os.path.relpath(site_dir / "docs", impl_repo),
              "spec": os.path.relpath(spec_repo, impl_repo), "collections": ["requirements"],
              "costs": os.path.relpath(site_dir / "docs" / "costs" / "costs.jsonl", impl_repo)}
    return {"template": tid, "status": meta.get("status"), "notes": meta.get("notes"), "verified": meta.get("verified", True),
            "block": block, "files": files, "manifest_base": manifest_base, "docs_base": docs_base,
            "overlay": set(T.render(tid, ctx)), "remove": [T.fill(r, ctx) for r in meta.get("remove") or []],
            "scaffold": [T.fill(c, ctx) for c in meta.get("scaffold") or []], "post": [T.fill(c, ctx) for c in meta.get("post") or []],
            "site_dir": site_dir, "site_files": T.render(tid, ctx, "docs-site"), "ledger": ledger}


def cmd_init(a) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import templates as T
    base = Path(a.dir).expanduser().resolve()
    where = layout_where(a, base)
    if not wants_design(a):
        where.pop("design", None)
    shared_design = None
    if getattr(a, "design_repo", None):
        # a design repository several products share (P79 §3): this definition joins it as an upstream
        shared_design = Path(a.design_repo).expanduser().resolve()
        dj = shared_design / ".specitout" / "docs.json"
        if not dj.exists() or "design" not in json.loads(dj.read_text()).get("tiers", {}):
            raise SystemExit(f"--design-repo {shared_design}: no design tier there (.specitout/docs.json)")
        if any(where.get(t) == where.get("design") for t in where if t != "design"):
            raise SystemExit("--design-repo: the layout places the design with another tier; use federated or a custom grouping without it")
        where["design"] = shared_design
    if a.impl:
        where["implementation"] = Path(a.impl).expanduser().resolve()
        if a.layout == "standalone":
            for t in DOC_TIERS:
                if t in where:
                    where[t] = where["implementation"]
    docs_tiers = [t for t in DOC_TIERS if t in where and where[t] != shared_design]
    plan: dict[Path, dict[str, str]] = {}
    for tier in docs_tiers:
        repo = where[tier]
        shared = sum(1 for t in docs_tiers if where[t] == repo) > 1       # document tiers sharing the site
        plan.setdefault(repo, {}).update(tier_files(tier, a.name, shared))
    for repo in set(where.values()) - {shared_design}:
        tiers = {t: {"repository": os.path.relpath(where[t], repo)} for t in where}
        for t in docs_tiers:
            if where[t] == repo:
                tiers[t].update({"source": f"{SRC_DIR[t]}/", "version": f"{SRC_DIR[t]}/VERSION", "docs": "docs/",
                                 "docsPrefix": f"{t}/" if sum(1 for x in docs_tiers if where[x] == repo) > 1 else ""})
        kinds = [t for t in where if where[t] == repo]
        manifest = {"project": repo.name, "kind": kinds if len(kinds) > 1 else kinds[0],
                    "forge": a.forge, "tiers": tiers, "review": {"preset": "standard"},
                    "specVersion": None if "implementation" in kinds else None}
        mpath = repo / ".specitout" / "sdd.json"
        if mpath.exists():
            existing = json.loads(mpath.read_text())
            clash = [t for t in kinds if t in (existing.get("tiers") or {})] or ([] if existing.get("tiers") else kinds)
            if clash:
                raise SystemExit(f"{mpath} already declares {', '.join(clash)} — refusing (R-INIT-*); nothing written")
        plan.setdefault(repo, {})[".specitout/sdd.json"] = json.dumps(manifest, indent=2) + "\n"
        tt_tiers = {}
        for t in docs_tiers:
            if where[t] == repo:
                tt_tiers["spec" if t == "specification" else t] = tier_config(t, a.name, tiers[t]["docsPrefix"], where, repo)
        if tt_tiers:
            cfg = {"docs": "docs", "tiers": tt_tiers}
            head = (TEMPLATES / "definition" / "site.yml").read_text().split("\nnav:")[0]
            if len(tt_tiers) > 1:
                head = head.replace("{{name}} Definition", "{{name}}")
                nav = ["nav:"]
                for k, t in tt_tiers.items():
                    title = TITLES["specification" if k == "spec" else k]
                    if k == "design":           # the design tier's nav is its outline (P79 §11)
                        nav.append(f"  - {title}:\n      # outline: design")
                    else:
                        nav.append(f"  - {title}:\n      - Home: {t['docs_prefix']}index.md\n"
                                   f"      - Change history: {t['docs_prefix']}meta/change-history.md")
                plan[repo]["site.yml"] = (head.rstrip() + "\n\n" + "\n".join(nav) + "\n").replace("{{name}}", a.name)
                for t in tt_tiers.values():
                    plan[repo].pop(f"{t['source']}/site.yml", None)
                cfg["site"] = "site.yml"
            else:
                only = next(iter(tt_tiers.values()))
                cfg["site"] = f"{only['source']}/site.yml"
                if "design" in tt_tiers:        # no nav: sio-docs build writes it from design/outline.md
                    plan[repo]["design/site.yml"] = (head.replace("{{name}} Definition", "{{name}} Design")
                                                     .rstrip() + "\n").replace("{{name}}", a.name)
            plan[repo][".specitout/docs.json"] = json.dumps(cfg, indent=2) + "\n"
    imp = None
    if a.impl_kind:
        irepo = where["implementation"]
        imp = impl_plan(a, irepo, where["specification"])
        man = json.loads(plan[irepo][".specitout/sdd.json"])
        man["implementation"] = imp["block"]
        man = T.merge(imp["manifest_base"], man)      # the template's defaults; init's computed values win
        plan[irepo][".specitout/sdd.json"] = json.dumps(man, indent=2) + "\n"
        dj = json.loads(plan[irepo].get(".specitout/docs.json") or "{}")
        dj["ledger"] = imp["ledger"]
        dj = T.merge(imp["docs_base"], dj)
        plan[irepo][".specitout/docs.json"] = json.dumps(dj, indent=2) + "\n"
        for rel, text in imp["files"].items():
            plan[irepo].setdefault(rel, text)
    report = {str(r): sorted(f for f in files if not (r / f).exists()) for r, files in plan.items()}
    skipped = {str(r): sorted(f for f in files if (r / f).exists() and f != ".specitout/sdd.json") for r, files in plan.items()}
    impl_out = None
    if imp:
        have = {c.split()[0]: bool(shutil.which(c.split()[0])) for c in imp["scaffold"] + imp["post"]}
        impl_out = {"template": imp["template"], "status": imp["status"], "verified": imp["verified"], "notes": imp["notes"],
                    "profiles": imp["block"]["profiles"], "scaffold": imp["scaffold"], "post": imp["post"],
                    "missing_tools": sorted(k for k, v in have.items() if not v),
                    "docs_worktree": str(imp["site_dir"]), "site_files": sorted(imp["site_files"])}
    if not a.apply:
        if shared_design:
            report[str(shared_design)] = [f".specitout/docs.json (design upstream gains {a.name}'s definition)"]
        print(json.dumps({"dry_run": True, "layout": a.layout, "write": report, "exists_untouched": skipped,
                          "implementation": impl_out}, indent=1))
        return
    for repo, files in plan.items():
        repo.mkdir(parents=True, exist_ok=True)
        if not (repo / ".git").exists():
            run(["git", "init", "-q"], cwd=repo)
        ran = []
        # Scaffolders run unattended: no stdin, CI mode, telemetry and analytics prompts off.
        senv = {**os.environ, "CI": "1", "NG_CLI_ANALYTICS": "false", "NEXT_TELEMETRY_DISABLED": "1",
                "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"}

        def tool_run(cmds: list[str]) -> None:
            for c in cmds:
                if shutil.which(c.split()[0]):
                    r = subprocess.run(c, shell=True, cwd=repo, capture_output=True, text=True, env=senv,
                                       stdin=subprocess.DEVNULL)
                    ran.append({"command": c, "ok": r.returncode == 0, "error": (r.stderr or "").strip()[-300:] or None})
                else:
                    ran.append({"command": c, "ok": False, "error": f"{c.split()[0]} not installed — run it later"})
        if imp and repo == where["implementation"] and not a.no_scaffold:
            tool_run(imp["scaffold"])          # the platform's own scaffolder first; the template's files go over it
        if imp and repo == where["implementation"] and not a.no_scaffold:
            for rel in imp["remove"]:          # the scaffolders' placeholders the template replaces
                (repo / rel).unlink(missing_ok=True)
        for rel, text in files.items():
            p = repo / rel
            overlay = imp is not None and repo == where["implementation"] and rel in imp["overlay"]
            if p.exists() and rel == ".gitignore" and imp is not None and repo == where["implementation"]:
                text = T.merge_lines(p.read_text(), text)     # keep the scaffolder's entries, add ours
            elif p.exists() and rel == "CLAUDE.md" and imp is not None and repo == where["implementation"] \
                    and text.splitlines()[0] not in p.read_text():
                text = text + "\n## From the scaffolder\n\n" + p.read_text()   # ours first, theirs kept
            elif p.exists() and rel != ".specitout/sdd.json" and not overlay:
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        if imp and repo == where["implementation"] and not a.no_scaffold:
            tool_run(imp["post"])              # steps that need the template's files (gradle wrapper, installs)
        if imp and repo == where["implementation"]:
            impl_out["scaffold_run"] = ran
            run(["git", "add", "-A"], cwd=repo)
            run(["git", "-c", "user.useConfigOnly=false", "commit", "-q", "-m", f"Initialize {a.name} ({imp['template']})"], cwd=repo, check=False)
            sd = imp["site_dir"]
            if not sd.exists():
                run(["git", "worktree", "add", "-q", "--orphan", "-b", "docs", str(sd)], cwd=repo)
                for rel, text in imp["site_files"].items():
                    q = sd / rel
                    q.parent.mkdir(parents=True, exist_ok=True)
                    q.write_text(text)
                run(["git", "add", "-A"], cwd=sd)
                run(["git", "commit", "-q", "-m", f"Implementation site for {a.name}"], cwd=sd, check=False)
        if (repo / ".specitout/docs.json").exists():
            docs(repo, "build", check=False)
    joined = None
    if shared_design:
        dj = shared_design / ".specitout" / "docs.json"
        cfg = json.loads(dj.read_text())
        ups = cfg["tiers"]["design"].setdefault("upstream", [])
        entry = {"tier": "definition", "repository": os.path.relpath(where["definition"], shared_design), "name": a.name}
        if not any(isinstance(u, dict) and u.get("name") == a.name for u in ups):
            ups.append(entry)
            dj.write_text(json.dumps(cfg, indent=2) + "\n")
        joined = {"design": str(shared_design), "upstream": entry,
                  "note": "the shared design cites this product's features qualified, e.g. "
                          f"`serves: [{a.name}:F-1]`, once it reads more than one definition"}
    brief = None
    if getattr(a, "brief", None):
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "source", "ingest", "--title", "Project brief",
                            *[x for f in a.brief for x in ("--file", str(Path(f).expanduser().resolve()))]],
                           cwd=where["definition"], capture_output=True, text=True)
        try:
            brief = json.loads(r.stdout)
        except json.JSONDecodeError:
            brief = {"error": (r.stderr or r.stdout).strip()[-400:]}
        brief["next"] = ("run the sdd-ingest skill on this batch: ingest-analyst proposes the first features, "
                         "personas, use cases and design items")
    print(json.dumps({"applied": True, "written": report, "implementation": impl_out, "shared_design": joined,
                      "brief": brief}, indent=1))


# ---------------------------------------------------------------------------
# context bundle (agent contract rule 2: addressed by ID, loads its own bundle)
# ---------------------------------------------------------------------------

def cmd_context(a) -> None:
    proj = find_project()
    d = sio("issues", "show", str(a.issue), "--project", str(proj))
    issue = d.get("issue", d)
    refs = issue.get("spec_refs") or issue.get("spec-refs") or []
    print(f"# issue {a.issue} · {issue.get('type')} · {', '.join(issue.get('labels') or [])} · {issue.get('title')}")
    print((issue.get("body") or "").strip()[:4000])
    e = env(proj)
    seen = set()
    for ref in refs:
        rid = re.split(r"[#.@]", str(ref).split(":")[-1])[0].upper() if "#" in str(ref) else str(ref).split(".")[0].split("@")[0]
        for t in e["tiers"].values():
            repo = Path(t["repository"])
            if (repo / ".specitout/docs.json").exists() and rid not in seen:
                out = docs(repo, "lens" if rid.startswith("R-") else "show", rid, check=False)
                if out.strip():
                    seen.add(rid)
                    print(f"\n# {rid} @ {t['version']}\n{out.strip()}")
    print(f"\nsources: issue#{a.issue} · " + " · ".join(f"{n}@{t['version']}" for n, t in e["tiers"].items() if t.get("version"))
          + (f" · {', '.join(sorted(seen))}" if seen else ""))


# ---------------------------------------------------------------------------
# change workflow (P61 branch and approval, P68 drafts and records)
# ---------------------------------------------------------------------------

def tier_roots(proj: Path) -> list[Path]:
    return [Path(t["repository"]) for t in env(proj)["tiers"].values() if (Path(t["repository"]) / ".specitout/docs.json").exists()] or [proj]


def docs_root(proj: Path) -> Path:
    """Where the project's documents are: the project, or (a prototype) its docs worktree."""
    return tier_roots(proj)[0]


def is_prototype(proj: Path) -> bool:
    return "prototype" in env(proj)["kind"]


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


# ---------------------------------------------------------------------------
# sources (P44, P65)
# ---------------------------------------------------------------------------

def next_n(d: Path, prefix: str) -> int:
    return 1 + max([int(m.group(1)) for p in d.glob(f"{prefix}-*") if (m := re.match(rf"{prefix}-(\d+)", p.name))] or [0])


def write_source(d: Path, title: str, text: str, extra: str = "") -> tuple[str, Path]:
    n = next_n(d, "SRC")
    p = d / f"SRC-{n}.md"
    p.write_text(f"---\nid: SRC-{n}\ntitle: {json.dumps(title)}\nrecorded: {dt.date.today().isoformat()}\n{extra}---\n\n"
                 + "\n".join("> " + ln if ln.strip() else ">" for ln in text.strip().splitlines()) + "\n")
    return f"SRC-{n}", p


IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".tif", ".tiff", ".bmp")
IWORK_EXT = (".pages", ".key", ".numbers")
IWORK_APP = {".pages": "Pages", ".key": "Keynote", ".numbers": "Numbers"}


def _xml_paras(xml: str, tag: str) -> list[str]:
    import html
    out = []
    for p in re.findall(rf"<{tag}:p[ >].*?</{tag}:p>", xml, re.S):
        txt = "".join(re.findall(rf"<{tag}:t[^>]*>([^<]*)</{tag}:t>", p))
        if txt.strip():
            head = re.search(r'<w:pStyle w:val="(?:Heading|Title)(\d?)"', p) if tag == "w" else None
            out.append(("#" * (int(head.group(1) or 1) + 1) + " " if head else "") + html.unescape(txt))
    return out


def _xlsx(z) -> str:
    """Each sheet as a Markdown table (shared strings resolved, formulas' cached values)."""
    import html
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S):
            shared.append(html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si))))
    attrs = lambda tag: dict(re.findall(r'([\w:]+)="([^"]*)"', tag))
    sheets = [attrs(t) for t in re.findall(r"<sheet\b[^>]*>", z.read("xl/workbook.xml").decode())]
    names = {x.get("name"): x.get("r:id") for x in sheets}
    rels = {x.get("Id"): x.get("Target", "") for x in map(attrs, re.findall(r"<Relationship\b[^>]*>", z.read("xl/_rels/workbook.xml.rels").decode()))}
    out = []
    for name, rid in names.items():
        target = rels.get(rid, "")
        path = "xl/" + target.lstrip("/").removeprefix("xl/")
        if path not in z.namelist():
            continue
        rows = []
        for row in re.findall(r"<row[^>]*>(.*?)</row>", z.read(path).decode(), re.S):
            cells = []
            for attrs, body in re.findall(r"<c([^>]*)>(.*?)</c>", row, re.S):
                v = re.search(r"<v>([^<]*)</v>", body) or re.search(r"<t[^>]*>([^<]*)</t>", body)
                val = html.unescape(v.group(1)) if v else ""
                if 't="s"' in attrs and val.isdigit() and int(val) < len(shared):
                    val = shared[int(val)]
                cells.append(val.replace("|", "\\|").replace("\n", " "))
            if any(c.strip() for c in cells):
                rows.append(cells)
        if rows:
            w = max(len(r) for r in rows)
            rows = [r + [""] * (w - len(r)) for r in rows]
            out.append(f"## Sheet {name}\n\n| " + " | ".join(rows[0]) + " |\n|" + "---|" * w + "\n"
                       + "\n".join("| " + " | ".join(r) + " |" for r in rows[1:]))
    return "\n\n".join(out)


def extract(f: Path) -> str | None:
    """Text of a document, standard library only: Markdown, text and HTML; DOCX paragraphs (headings kept);
    PPTX slide by slide with speaker notes; XLSX sheets as tables; SVG text. None for what an agent reads
    itself (PDF, images) and for Apple iWork files: those are kept as assets."""
    import html
    import zipfile
    ext = f.suffix.lower()
    if ext in (".md", ".markdown", ".txt"):
        return f.read_text()
    if ext in (".html", ".htm"):
        t = re.sub(r"<(script|style)\b.*?</\1>", "", f.read_text(errors="replace"), flags=re.S | re.I)
        t = re.sub(r"</(p|div|li|h\d|tr|br)\s*>|<br\s*/?>", "\n", t, flags=re.I)
        return html.unescape(re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", "", t))).strip()
    if ext == ".svg":
        t = f.read_text(errors="replace")
        bits = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
                for x in re.findall(r"<(?:title|desc|text)\b[^>]*>(.*?)</(?:title|desc|text)>", t, re.S)]
        return "SVG text (the drawing itself is the asset):\n\n" + "\n".join(b for b in bits if b) if any(bits) else None
    if ext not in (".docx", ".pptx", ".xlsx"):
        return None
    with zipfile.ZipFile(f) as z:
        if ext == ".docx":
            return "\n\n".join(_xml_paras(z.read("word/document.xml").decode(), "w"))
        if ext == ".xlsx":
            return _xlsx(z)
        names = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))
        parts = []
        for n in names:
            k = re.findall(r"\d+", n)[-1]
            parts.append(f"## Slide {k}\n\n" + "\n".join(_xml_paras(z.read(n).decode(), "a")))
            rel = f"ppt/slides/_rels/slide{k}.xml.rels"
            if rel in z.namelist():
                media = re.findall(r'Target="\.\./media/([^"]+)"', z.read(rel).decode())
                if media:
                    parts.append("Images: " + ", ".join(media))
            note = f"ppt/notesSlides/notesSlide{k}.xml"
            if note in z.namelist():
                parts.append("Notes: " + " ".join(_xml_paras(z.read(note).decode(), "a")))
        return "\n\n".join(parts)


def office_media(f: Path, dest: Path) -> list[str]:
    """Images embedded in a DOCX, PPTX or XLSX (a brief's mockups and screenshots), copied out for the agent."""
    import zipfile
    if f.suffix.lower() not in (".docx", ".pptx", ".xlsx"):
        return []
    out = []
    with zipfile.ZipFile(f) as z:
        for n in z.namelist():
            if re.match(r"(word|ppt|xl)/media/[^/]+$", n) and n.lower().endswith(IMAGE_EXT + (".svg", ".emf", ".wmf")):
                dest.mkdir(parents=True, exist_ok=True)
                (dest / Path(n).name).write_bytes(z.read(n))
                out.append(Path(n).name)
    return sorted(out)


def iwork_assets(f: Path, d: Path, n: int, convert: bool) -> tuple[str, list[str]]:
    """An Apple Pages, Keynote or Numbers document (a package folder or a zip). Its body is not readable without
    the app, so keep what is: the embedded preview PDF or images; with --convert, ask the app (macOS) to export a PDF."""
    import zipfile
    kept = []
    out = d / "assets" / f"SRC-{n}"
    out.mkdir(parents=True, exist_ok=True)
    if convert and sys.platform == "darwin":
        pdf = out / f"{f.stem}.pdf"
        app = IWORK_APP[f.suffix.lower()]
        script = (f'tell application "{app}"\nset d to open POSIX file "{f}"\n'
                  f'export d to POSIX file "{pdf}" as PDF\nclose d saving no\nend tell')
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=300)
        if r.returncode == 0 and pdf.exists():
            kept.append(pdf.name)
    if not kept:
        entries = {}
        if f.is_dir():
            entries = {p.relative_to(f).as_posix(): p.read_bytes() for p in f.rglob("*")
                       if p.is_file() and re.search(r"(?i)(preview[^/]*\.(pdf|jpe?g|png)|QuickLook/[^/]+\.(pdf|jpe?g|png))$", p.as_posix())}
        elif zipfile.is_zipfile(f):
            with zipfile.ZipFile(f) as z:
                entries = {k: z.read(k) for k in z.namelist()
                           if re.search(r"(?i)(preview[^/]*\.(pdf|jpe?g|png)|QuickLook/[^/]+\.(pdf|jpe?g|png))$", k)}
        for k, data in sorted(entries.items()):
            (out / Path(k).name).write_bytes(data)
            kept.append(Path(k).name)
    note = (f"Apple {IWORK_APP[f.suffix.lower()]} document {f.name}. Kept in assets/SRC-{n}/: {', '.join(kept) or 'nothing readable'}. "
            + ("" if any(k.endswith(".pdf") for k in kept) and len(kept) == 1 else
               "Its text is not readable without the app: read the preview, and ask for a PDF or DOCX export (or rerun with --convert) "
               "when the preview does not show everything."))
    return note, kept


def source_dir(proj: Path, tier: str | None) -> Path:
    """Where this repository keeps its sources: the named tier's, else the definition's, else the first tier held here."""
    here = {proj.resolve()}
    wt = (json.loads((proj / ".specitout" / "sdd.json").read_text()).get("docs") or {}).get("worktree")
    if wt:                             # a prototype keeps its document tiers on the docs worktree (VibeItOut)
        here.add((proj / wt).resolve())
    tiers = {k: v for k, v in env(proj)["tiers"].items() if v.get("source") and Path(v["repository"]).resolve() in here}
    if tier and tier not in tiers:
        raise SystemExit(f"--tier {tier}: this repository holds {', '.join(tiers) or 'no document tier'}")
    if not tiers:
        raise SystemExit("this repository holds no document tier; ingest in the definition or design repository")
    t = tiers.get(tier or "definition") or next(iter(tiers.values()))
    return Path(t["repository"]) / (t.get("source") or "definition/") / "sources"


def cmd_source(a) -> None:
    proj = find_project()
    d = source_dir(proj, a.tier)
    d.mkdir(parents=True, exist_ok=True)
    if a.op == "add":
        if not a.title:
            raise SystemExit("source add needs --title")
        sid, p = write_source(d, a.title, a.text if a.text is not None else Path(a.file[0]).read_text())
        print(json.dumps({"source": sid, "path": str(p)}))
        return
    files = [Path(f).expanduser().resolve() for f in a.file or []]
    if not files or any(not (f.is_file() or (f.is_dir() and f.suffix.lower() in IWORK_EXT)) for f in files):
        raise SystemExit("source ingest needs --file for each document, and each must exist")
    made = []
    for f in files:
        n = next_n(d, "SRC")
        ext = f.suffix.lower()
        extra = []
        if ext in IWORK_EXT:
            text, extra = iwork_assets(f, d, n, a.convert)
        else:
            text = extract(f)
            if text is None or ext == ".svg":     # kept as an asset; cited by page or slide (SRC-n#p4)
                (d / "assets").mkdir(exist_ok=True)
                shutil.copy2(f, d / "assets" / f"SRC-{n}{ext}")
                kind = "image" if ext in IMAGE_EXT + (".svg",) else "document"
                note = (f"Asset: assets/SRC-{n}{ext} (from {f.name}), an {kind}. Read it directly; cite "
                        + ("regions as SRC-{n}#<what it shows>" if kind == "image" else f"pages as SRC-{n}#p<n>") + ".")
                text = note if text is None else note + "\n\n" + text
            extra = office_media(f, d / "assets" / f"SRC-{n}")
            if extra:
                text += f"\n\nEmbedded images (assets/SRC-{n}/): " + ", ".join(extra)
        sid, p = write_source(d, f.stem if len(files) > 1 or not a.title else a.title, text, f"file: {json.dumps(f.name)}\n")
        made.append({"source": sid, "path": str(p), "text": not text.startswith(("Asset:", "Apple ")), "images": extra})
    n = next_n(d, "ING")
    ing = d / f"ING-{n}.md"
    ing.write_text(f"---\nid: ING-{n}\ntitle: {json.dumps(a.title or files[0].stem)}\nrecorded: {dt.date.today().isoformat()}\n"
                   f"sources: [{', '.join(m['source'] for m in made)}]\nstatus: pending\n"
                   + (f"issue: {a.issue}\n" if a.issue else "") + "---\n\n"
                   "Candidates (features, change requests, use cases, design items and changes to existing ones, questions) "
                   "are proposed by `ingest-analyst` on the batch's issue; the owner accepts or rejects each definition "
                   "candidate and the designer each design candidate.\n")
    print(json.dumps({"batch": f"ING-{n}", "path": str(ing), "sources": made}, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser(prog="sio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("env")
    s = sub.add_parser("init"); s.add_argument("--name", required=True); s.add_argument("--layout", choices=list(LAYOUTS) + ["custom"], required=True)
    s.add_argument("--group", action="append", help="with --layout custom: the tiers one repository holds, comma-separated (repeat per repository)")
    s.add_argument("--design-repo", help="an existing design repository several products share: this definition joins its upstream")
    s.add_argument("--brief", action="append", help="a project brief or design brief to ingest into the new definition (repeatable)")
    s.add_argument("--design", choices=["auto", "yes", "no"], default="auto",
                   help="a design tier (P79); auto: yes unless --impl-kind is library, cli or service")
    s.add_argument("--dir", required=True); s.add_argument("--impl"); s.add_argument("--forge", default="none"); s.add_argument("--apply", action="store_true")
    s.add_argument("--impl-kind", choices=["app", "library", "cli", "service", "other"]); s.add_argument("--lang"); s.add_argument("--platform")
    s.add_argument("--framework"); s.add_argument("--targets"); s.add_argument("--deps"); s.add_argument("--template")
    s.add_argument("--bundle-prefix"); s.add_argument("--no-scaffold", action="store_true")
    s = sub.add_parser("context"); s.add_argument("issue", type=int)
    s = sub.add_parser("change"); s.add_argument("op", choices=["start", "record", "validate", "apply", "drafts"])
    s.add_argument("issue", nargs="?", type=int); s.add_argument("ids", nargs="*"); s.add_argument("--new", action="append")
    s.add_argument("--kind", default="revision"); s.add_argument("--summary"); s.add_argument("--bump", default="minor")
    s.add_argument("--no-git", action="store_true")
    s = sub.add_parser("handoff"); s.add_argument("--to", required=True); s.add_argument("--from", dest="frm"); s.add_argument("--file", action="store_true")
    s.add_argument("--tier", choices=list(DOC_TIERS), help="the tier whose release is handed off (default: the first this repository holds)")
    s = sub.add_parser("reconcile"); s.add_argument("--file", action="store_true")
    s = sub.add_parser("source"); s.add_argument("op", choices=["add", "ingest"]); s.add_argument("--title")
    s.add_argument("--text"); s.add_argument("--file", action="append"); s.add_argument("--issue", type=int)
    s.add_argument("--tier", choices=list(DOC_TIERS), help="the tier whose sources/ to use (default: the definition, else the first tier here)")
    s.add_argument("--convert", action="store_true", help="Apple iWork files: export a PDF through the app (macOS)")
    a = ap.parse_args()
    if a.cmd == "env":
        print(json.dumps(env(find_project()), indent=1))
    else:
        {"init": cmd_init, "context": cmd_context, "change": cmd_change, "handoff": cmd_handoff,
         "reconcile": cmd_reconcile, "source": cmd_source}[a.cmd](a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
