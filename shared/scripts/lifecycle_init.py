"""lifecycle_init — `sio init` (P66, P75, P79): where each tier lives, the tier configuration and files, the
implementation plan, and the command. Split out of lifecycle.py, which re-exports every name here."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from lifecycle_common import ROOT, TEMPLATES, docs, run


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


def mockup_pack(a, design: bool) -> str | None:
    """The pack a new design tier names (R-LIFE-029 C1, C2): `--mockup-pack`, else `base`; None with no design tier.
    Refuses `--mockup-pack` without a design tier and an id R-DOCS-030.C1 rejects, before anything is written."""
    given = getattr(a, "mockup_pack", None)
    if not design:
        if given is not None:
            raise SystemExit("--mockup-pack needs a design tier this init creates (--design yes, or --design auto "
                             "with an app or other kind; a --design-repo joins a design that names its own pack)")
        return None
    pack = "base" if given is None else given
    sys.path.insert(0, str(ROOT / "lib"))
    import sio_mockups
    if not isinstance(pack, str) or not sio_mockups.PACK.fullmatch(pack):
        raise SystemExit(f"--mockup-pack {pack!r}: a mockup pack id is lower-case letters, digits and hyphens")
    return pack


def tier_config(tier: str, name: str, prefix: str, where: dict, repo: Path, pack: str | None = None) -> dict:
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
    if tier == "design" and pack:
        cfg["mockups"] = {"pack": pack}              # R-LIFE-029 C1: in docs.json, never in sdd.json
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
    pack = mockup_pack(a, "design" in docs_tiers)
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
                tt_tiers["spec" if t == "specification" else t] = tier_config(t, a.name, tiers[t]["docsPrefix"], where, repo, pack)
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
        r = subprocess.run([sys.executable, str(Path(__file__).resolve().with_name("lifecycle.py")), "source", "ingest", "--title", "Project brief",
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
