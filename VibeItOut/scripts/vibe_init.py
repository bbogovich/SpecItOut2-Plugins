"""`vio init --layout prototype`: the repository, its docs worktree, its issues branch and the templates."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from vibe_common import (HEALTH_DEFAULTS, ROOT, TEMPLATES, Refusal, Usage, dirty, docs_tool, git, run, source_record)

DESIGN_PREFIXES = ["UC-", "FL-", "SCR-", "DLG-", "JR-", "APP-", "PAT-", "ST-", "UXR-", "TOK-", "CMP-", "LIB-", "UXD-", "UXQ-"]
NO_UI_KINDS = ("library", "cli", "service")


CLAUDE_MD = """# {name} — a VibeItOut prototype

Code is on this branch (`{branch}`). The documents ({tiers}) are on `docs`, checked out at
`../{docs}`. Never edit them here, and never put code there.

- A request to build or change something: the `vibe-change` skill. It defines, designs, specifies and queues;
  the queue builds (`vibe-run`), one issue per clean session.
- A question the documents and the vault cannot answer: comment it on the issue, label it
  `needs-clarification`, move on. Answers: `vibe-answer`.
- Every issue ends with `vio commit <issue> --summary …`: docs first, then code.
- Build: `{build}` · Test: `{test}`. Policies load on demand (`vio-policy need <topic>`).
"""

IMPL_INDEX = """# {name} — implementation

How the code on `main` realizes the specification: modules, data flow, build and run, configuration,
decisions taken in code and known debt. Pages cite the A- and R- items they realize.

- [Architecture](architecture/index.md)

## Build and run

- Build: `{build}`
- Test: `{test}`
"""

IMPL_ARCH = """# Architecture

One page per module under this folder: its purpose, the A-/R- items it realizes, its data flow,
configuration and known debt.
"""


def ns_impl(a) -> argparse.Namespace:
    """The arguments lifecycle.impl_plan expects; no --impl-kind means the generic template."""
    return argparse.Namespace(name=a.name, impl_kind=a.impl_kind or "other", lang=a.lang, platform=a.platform,
                              framework=a.framework, targets=a.targets, deps=a.deps,
                              template=a.template or (None if a.impl_kind else "generic"), bundle_prefix=a.bundle_prefix)


# This plugin's commands are vio, vio-docs, vio-policy, vio-cost, vio-delegate. The shared templates name SpecItOut's
# (sio, …), because SpecItOut's init and graduation also use them; a prototype's copies get this plugin's names.
CMD_NAME = re.compile(r"(?<!import )(?:(?<![\w.-])|(?<=\\b))sio(?=(?:-(?:docs|policy|cost|delegate))?(?![\w-]|\.\w))")


def vio_text(text: str) -> str:
    return CMD_NAME.sub("vio", text)


def tier_template(tier: str, name: str) -> dict[str, str]:
    out = {}
    base = TEMPLATES / tier
    for p in sorted(base.rglob("*")):
        rel = p.relative_to(base).as_posix()
        # the design's render templates stay in the plugin; design/templates/ holds only a project's overrides
        if p.is_file() and p.name != ".DS_Store" and rel != "site.yml" and not (tier == "design" and rel.startswith("templates/")):
            out[f"{tier}/{rel}"] = vio_text(p.read_text().replace("{{name}}", name).replace("{{prefix}}", ""))
    return out


def docs_config(name: str, design: bool = False, pack: str | None = None) -> dict:
    d = json.loads((TEMPLATES / "docs.definition.json").read_text())
    s = json.loads((TEMPLATES / "docs.specification.json").read_text())
    d.update(title=f"{name} Definition", source="definition", docs_prefix="definition/")
    d["external_prefixes"] = sorted(set(d.get("external_prefixes") or []) | {"R-", "A-", "M-", "ADR-", "TC-"})
    s.update(title=f"{name} Specification", source="specification", docs_prefix="specification/")
    s["external_prefixes"] = sorted(set(s.get("external_prefixes") or []) | {"F-", "SRC-", "UC-", "UX-"}
                                    | (set(DESIGN_PREFIXES) if design else set()))
    impl = {"title": f"{name} Implementation", "source": "implementation", "docs_prefix": "implementation/",
            "page_version_key": "impl_version", "collections": {}}
    tiers = {"definition": d}
    if design:                         # P79: screens, flows and use cases live in the design tier, not the definition
        d["collections"].pop("design", None)
        g = json.loads((TEMPLATES / "docs.design.json").read_text())
        g.update(title=f"{name} Design", source="design", docs_prefix="design/", upstream=["definition"])
        if pack:
            g["mockups"] = {"pack": pack}              # R-LIFE-029 C1: in docs.json, never in sdd.json
        tiers["design"] = g
    tiers.update(specification=s, implementation=impl)
    return {"docs": "docs", "site": "site.yml", "tiers": tiers,
            "ledger": {"dir": "implementation/ledger", "spec": ".", "spec_tier": "specification",
                       "collections": ["requirements"], "site": "implementation/narrative",
                       "costs": "implementation/costs/costs.jsonl"}}


def site_yml(name: str, design: bool = False) -> str:
    head = (TEMPLATES / "definition" / "site.yml").read_text().split("\nnav:")[0]
    head = head.replace("{{name}} Definition", name).replace("{{name}}", name)
    nav = ["nav:", "  - Definition:", "      - Home: definition/index.md",
           "      - Change history: definition/meta/change-history.md"]
    if design:                         # the design tier's outline (design/outline.md) is its nav
        nav += ["  - Design:", "      # outline: design"]
    nav += ["  - Specification:", "      - Home: specification/index.md",
            "      - Change history: specification/meta/change-history.md"]
    nav += ["  - Implementation:", "      - Home: implementation/index.md",
            "      - Architecture: implementation/architecture/index.md"]
    return head.rstrip() + "\n\n" + "\n".join(nav) + "\n"


PAGES_WORKFLOW = """# Publishes the documentation site (this docs branch) to GitHub Pages with Zensical (policy docs-sites).
# Settings → Pages → Source: GitHub Actions.
name: pages
on:
  push:
    branches: [docs]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency: { group: pages, cancel-in-progress: true }
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python -m pip install -r requirements.txt
      - run: zensical build --clean
      - name: Root page
        run: |  # a site without docs/index.md sends / to its first tier
          if [ ! -f site/index.html ]; then
            for d in definition design specification implementation; do [ -d "site/$d" ] && break; done
            printf '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=%s/">\\n' "$d" > site/index.html
          fi
      - uses: actions/upload-pages-artifact@v3
        with: { path: site }
  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment: { name: github-pages, url: "${{ steps.deployment.outputs.page_url }}" }
    steps:
      - id: deployment
        uses: actions/deploy-pages@v4
"""


def on_github(repo: Path, forge: str) -> bool:
    if forge == "github":
        return True
    url = run(["git", "remote", "get-url", "origin"], repo, check=False).stdout.strip() if (repo / ".git").exists() else ""
    return forge in ("none", "", None) and re.search(r"github\.com[:/]", url) is not None


def merged_settings(old: str | None, allow: list[str]) -> str:
    """An existing .claude/settings.json with VibeItOut enabled and the allow list extended; refuses SpecItOut."""
    cfg = json.loads(old) if old else {}
    plugins = cfg.setdefault("enabledPlugins", {})
    if plugins.get("specitout@specitout-plugins"):
        raise Refusal(".claude/settings.json enables specitout; a project has exactly one of SpecItOut and VibeItOut")
    plugins["vibeitout@specitout-plugins"] = True
    perms = cfg.setdefault("permissions", {})
    perms["allow"] = sorted(set(perms.get("allow") or []) | set(allow))
    return json.dumps(cfg, indent=2) + "\n"


def cmd_init(a) -> dict:
    if a.layout != "prototype":
        raise Usage("VibeItOut's init makes only --layout prototype; other layouts are SpecItOut's (lifecycle.py)")
    base = Path(a.dir).expanduser().resolve()
    if a.existing:                     # adopt a repository that already has code: --dir is the repository itself
        repo = base
        docs = repo.parent / f"{repo.name}.docs"
        if not (repo / ".git").exists():
            raise Refusal(f"--existing: {repo} is not a git repository")
        if dirty(repo):
            raise Refusal(f"--existing: {repo} has uncommitted changes; commit or stash them first")
        if run(["git", "rev-parse", "--verify", "--quiet", "refs/heads/docs"], repo, check=False).stdout.strip():
            raise Refusal(f"--existing: {repo} already has a docs branch; nothing written")
    else:
        repo, docs = base / a.name, base / f"{a.name}.docs"
    if (repo / ".specitout" / "sdd.json").exists():
        raise Refusal(f"{repo} already holds a SpecItOut manifest — refusing; nothing written")
    if docs.exists() and any(docs.iterdir()):
        raise Refusal(f"{docs} exists and is not empty — refusing; nothing written")
    sys.path.insert(0, str(ROOT / "scripts"))
    import lifecycle                                       # the copied SpecItOut lifecycle: impl templates
    ni = ns_impl(a)
    try:
        imp = lifecycle.impl_plan(ni, repo, docs)
    except SystemExit as e:
        raise Refusal(str(e))
    block = imp["block"]
    rel_docs = f"../{docs.name}"
    block["site"] = {"branch": "docs", "worktree": rel_docs}
    for k in ("build", "test"):
        if getattr(a, k, None):
            block[k] = getattr(a, k)
    build, test = block.get("build") or "—", block.get("test") or "—"
    branch = (run(["git", "branch", "--show-current"], repo, check=False).stdout.strip() or "main") if a.existing else "main"
    design = a.design == "yes" or (a.design == "auto" and a.impl_kind not in NO_UI_KINDS)
    tiers = ["definition"] + (["design"] if design else []) + ["specification", "implementation"]
    try:
        pack = lifecycle.mockup_pack(a, design)
    except SystemExit as e:
        raise Refusal(str(e))
    manifest = {
        "project": a.name, "kind": "prototype", "forge": a.forge,
        "docs": {"branch": "docs", "worktree": rel_docs, "tiers": tiers},
        "tiers": {
            "definition": {"repository": rel_docs, "source": "definition/", "version": "definition/VERSION",
                           "docs": "docs/", "docsPrefix": "definition/"},
            **({"design": {"repository": rel_docs, "source": "design/", "version": "design/VERSION",
                           "docs": "docs/", "docsPrefix": "design/"}} if design else {}),
            "specification": {"repository": rel_docs, "source": "specification/", "version": "specification/VERSION",
                              "docs": "docs/", "docsPrefix": "specification/"},
            "implementation": {"repository": "."}},
        "spec": f"{rel_docs}/docs/specification",
        "review": {"preset": "prototype"},
        "health": {"audit_every": HEALTH_DEFAULTS["audit_every"], "thresholds": "defaults"},
        "labels": [{"name": "refactor", "description": "Behaviour-preserving change, usually filed by an auditor"}],
        "implementation": block,
    }
    main_files = {} if a.existing else {rel: vio_text(text) for rel, text in imp["files"].items()}
    section = CLAUDE_MD.format(name=a.name, build=build, test=test, branch=branch, docs=docs.name, tiers=", ".join(
        t if t != "implementation" else "the implementation site" for t in tiers))
    old_md = (repo / "CLAUDE.md").read_text() if a.existing and (repo / "CLAUDE.md").exists() else ""
    main_files["CLAUDE.md"] = (old_md.rstrip("\n") + "\n\n" + section) if old_md else section
    main_files[".specitout/sdd.json"] = json.dumps(manifest, indent=2) + "\n"
    allow = ["Bash(vio:*)", "Bash(vio-docs:*)", "Bash(vio-policy:*)", "Bash(sio-vault:*)", "Bash(vio-cost:*)",
             "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)"]
    for c in (block.get("build"), block.get("test")):
        if c:
            allow.append(f"Bash({c.split(' ')[0]}:*)")
    old_settings = repo / ".claude" / "settings.json"
    main_files[".claude/settings.json"] = merged_settings(
        old_settings.read_text() if a.existing and old_settings.exists() else None, allow)
    gi = main_files.get(".gitignore", (repo / ".gitignore").read_text() if a.existing and (repo / ".gitignore").exists() else "")
    if ".specitout/run.json" not in gi.splitlines():
        main_files[".gitignore"] = gi.rstrip("\n") + "\n.specitout/run.json\n"
    docs_files = {**tier_template("definition", a.name), **(tier_template("design", a.name) if design else {}),
                  **tier_template("specification", a.name)}
    docs_files["implementation/narrative/index.md"] = IMPL_INDEX.format(name=a.name, build=build, test=test)
    docs_files["implementation/narrative/architecture/index.md"] = IMPL_ARCH
    docs_files["site.yml"] = site_yml(a.name, design)
    docs_files[".specitout/docs.json"] = json.dumps(docs_config(a.name, design, pack), indent=2) + "\n"
    docs_files[".gitignore"] = "site/\n.tt-check/\n.cache/\n.venv/\n.DS_Store\n"
    if on_github(repo, a.forge):
        docs_files[".github/workflows/pages.yml"] = PAGES_WORKFLOW
    desc = Path(a.description_file).read_text() if a.description_file else a.description
    if desc:
        docs_files["definition/sources/SRC-1.md"] = source_record(1, f"{a.name}: the developer's description", desc)
    plan = {"repository": str(repo), "docs_worktree": str(docs), "branches": [branch, "docs (orphan)", "issues (orphan)"],
            **({"existing": "adopted: only CLAUDE.md, .gitignore, .claude/settings.json and .specitout/sdd.json are written on "
                f"{branch}; no template files, no scaffold"} if a.existing else {}),
            "tiers": tiers, "design": "yes" if design else f"no ({'--design no' if a.design == 'no' else f'a {a.impl_kind} has no UI'}; --design yes to add it)",
            "template": imp["template"], "profiles": block["profiles"], "scaffold": imp["scaffold"],
            "main": sorted(main_files), "docs": sorted(docs_files)}
    if not a.apply:
        return {"dry_run": True, **plan, "next": "rerun with --apply to write it"}

    repo.mkdir(parents=True, exist_ok=True)
    if not (repo / ".git").exists():
        git(repo, "init", "-q", "-b", "main")
    ran = []
    if not a.no_scaffold and not a.existing:
        for c in imp["scaffold"]:
            if shutil.which(c.split()[0]):
                r = subprocess.run(c, shell=True, cwd=repo, capture_output=True, text=True)
                ran.append({"command": c, "ok": r.returncode == 0})
        for rel in imp["remove"]:
            (repo / rel).unlink(missing_ok=True)
    for rel, text in main_files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    if a.existing:
        git(repo, "add", "--", *main_files)
        git(repo, "commit", "-q", "-m", f"Adopt VibeItOut for {a.name}: manifest, CLAUDE.md, settings; documents on the docs branch")
    else:
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"Initialize {a.name}: a VibeItOut prototype ({imp['template']})")
    git(repo, "worktree", "add", "-q", "--orphan", "-b", "docs", str(docs))
    for rel, text in docs_files.items():
        p = docs / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    b = docs_tool(docs, "build")
    if b.returncode:
        raise Refusal(f"vio-docs build failed in {docs}: {(b.stderr or b.stdout).strip()[-400:]}")
    git(docs, "add", "-A")
    git(docs, "commit", "-q", "-m", f"Documentation tiers for {a.name}: {', '.join(tiers)}")
    if not run(["git", "rev-parse", "--verify", "--quiet", "refs/heads/issues"], repo, check=False).stdout.strip():
        tree = subprocess.run(["git", "mktree"], cwd=repo, input="", capture_output=True, text=True).stdout.strip()
        c = git(repo, "commit-tree", tree, "-m", "Create orphan issues branch (SpecItOut issue history)")
        git(repo, "update-ref", "refs/heads/issues", c, "")
    chk = docs_tool(docs, "check")
    return {"applied": True, **plan, "scaffold_run": ran, "docs_check": "OK" if chk.returncode == 0 else
            chk.stdout.strip().splitlines()[-5:],
            "next": f"cd {repo}; describe the product to the vibe-change skill, then `vio run play`"}
