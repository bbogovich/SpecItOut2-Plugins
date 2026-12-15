#!/usr/bin/env python3
"""VibeItOut commands of `vio` (proposal P71): the prototype repository, run control, linked commits,
health and graduation.

    vio init --name N --layout prototype --dir D [--impl-kind K --lang L --platform P,.. --framework F
             --targets T,.. --deps a,b --template ID --bundle-prefix P --no-scaffold] [--forge F]
             [--description TEXT | --description-file F] [--design auto|yes|no] [--existing]
             [--build CMD] [--test CMD] [--apply]
                      one repository: code on `main`, the documentation tiers (definition, design when the
                      product has a UI, specification, implementation) on an orphan `docs` branch checked
                      out at ../N.docs, an orphan `issues` branch (dry run unless --apply); --existing adopts the
                      repository at D instead (its own files kept; docs at ../<folder>.docs)
    vio run play [--allow-red]|pause|stop|status|next
                      run control in the untracked .specitout/run.json; status adds the queue's counts;
                      next: the issue the runner takes next (planned entries are dispatched to the run); red code
                      health holds features back (held_by_health) unless play --allow-red
    vio commit ISSUE --summary S [--no-doc-change REASON] [--spec-ref ID ...] [--refactor]
                      the docs commit, then the code commit carrying Issue:, Docs: and Spec-Ref: trailers.
                      [--code PATH ...] [--docs PATH ...]: with neither, every changed file of both worktrees;
                      with one, only that side is committed and the other side's changes stay (left_uncommitted)
    vio health [--run-tests] [--mark-audit]
                      decay signals from git and files; status green|amber|red with advice
    vio graduate --check [--run-tests] | --freeze [--known-gap T ...] [--apply]
               | --to DIR --name N --layout federated|consolidated|standalone [--impl-kind …] [--apply]

Every command prints one JSON document. Errors print {"error": …} and exit 1 (a refusal or a failed
step) or 2 (bad usage). Standard library only; git is required.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
SIO_DOCS = [sys.executable, str(ROOT / "lib" / "sio_docs.py")]
TIERS = ("definition", "specification", "implementation")
ITEM_TIERS = ("definition", "design", "specification")     # tiers of items and change records; design is optional
DESIGN_PREFIXES = ["UC-", "FL-", "SCR-", "DLG-", "JR-", "APP-", "PAT-", "ST-", "UXR-", "TOK-", "CMP-", "LIB-", "UXD-", "UXQ-"]
NO_UI_KINDS = ("library", "cli", "service")
RANK = {"green": 0, "amber": 1, "red": 2}
HEALTH_DEFAULTS = {
    "audit_every": 10, "churn_window": 40, "churn_hot_share": 0.25, "churn_hot_min": 5,
    "large_file_lines": 800, "large_red": 3, "dup_window": 6, "dup_amber": 5, "dup_red": 20,
    "todo_amber": 25, "todo_red": 75, "test_ratio_min": 0.25, "suspects_amber": 1,
    "unstable_changes": 5, "large_file_limits": {}, "untested_amber": 1,
}
CODE_EXT = {".py", ".swift", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".c", ".h", ".cpp", ".hpp", ".cc", ".m", ".mm",
            ".cs", ".java", ".kt", ".kts", ".go", ".rs", ".rb", ".php", ".scala", ".sh", ".lua", ".dart", ".vue",
            ".svelte", ".css", ".scss", ".html", ".sql", ".ex", ".exs", ".fs", ".zig", ".xaml", ".qml", ".r", ".jl"}
TEST_RE = re.compile(r"(^|/)(tests?|Tests|__tests__|spec|specs|androidTest|testing)/|(^|/)test_[^/]+$|"
                     r"_test\.\w+$|\.test\.\w+$|\.spec\.\w+$|Tests?\.\w+$")
DOC_PATH = re.compile(r"^(definition|design|specification|implementation)/")


class Refusal(Exception):
    """A refusal or a failed step: printed as {"error": …}, exit 1."""


class Usage(Exception):
    """Bad usage: printed as {"error": …}, exit 2."""


def emit(obj: dict) -> None:
    print(json.dumps(obj, indent=1, ensure_ascii=False))


# ---------------------------------------------------------------------------
# git and the shared tools
# ---------------------------------------------------------------------------

def run(cmd: list[str], cwd: Path | None = None, check: bool = True, timeout: int = 300) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if check and r.returncode != 0:
        raise Refusal(f"{' '.join(cmd[:3])}…: {(r.stderr or r.stdout).strip()[-600:]}")
    return r


def ident(cwd: Path) -> list[str]:
    """A fallback identity only where git has none configured."""
    r = run(["git", "config", "user.email"], cwd, check=False)
    return [] if r.stdout.strip() else ["-c", "user.name=VibeItOut", "-c", "user.email=vibeitout@localhost"]


def git(cwd: Path, *args: str, check: bool = True) -> str:
    return run(["git", *ident(cwd), *args] if args and args[0] in ("commit", "commit-tree", "tag") else ["git", *args],
               cwd, check).stdout.strip()


def docs_tool(docs: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return run([*SIO_DOCS, "--root", str(docs), *args], check=check)


def client(*args: str, timeout: int = 60) -> tuple[bool, dict]:
    """The issue client through this plugin's `vio` (the prototype shim): (ok, parsed JSON)."""
    try:
        r = run([str(ROOT / "bin" / "vio"), *args], check=False, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, {"error": str(e)}
    try:
        data = json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        data = {"error": (r.stderr or r.stdout).strip()[-300:]}
    return r.returncode == 0 and "error" not in data, data


# ---------------------------------------------------------------------------
# The project
# ---------------------------------------------------------------------------

class Proto:
    def __init__(self, main: Path):
        self.main = main
        self.manifest = json.loads((main / ".specitout" / "sdd.json").read_text())
        d = self.manifest.get("docs") or {}
        self.docs = (main / d.get("worktree", f"../{main.name}.docs")).resolve()
        self.branch = d.get("branch", "docs")
        self.name = self.manifest.get("project") or main.name

    @property
    def run_file(self) -> Path:
        return self.main / ".specitout" / "run.json"

    def run_state(self) -> dict:
        try:
            return json.loads(self.run_file.read_text())
        except (OSError, ValueError):
            return {"state": "stopped"}

    def save_run(self, st: dict) -> None:
        self.run_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.run_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, indent=1) + "\n")
        tmp.replace(self.run_file)

    @property
    def item_tiers(self) -> list[str]:
        """The item tiers this prototype has, in order (design only when it was made with one)."""
        have = (self.manifest.get("docs") or {}).get("tiers") or list(TIERS)
        return [t for t in ITEM_TIERS if t in have]

    def versions(self) -> dict:
        return {t: self.version(t) for t in self.item_tiers}

    def version(self, tier: str) -> str | None:
        p = self.docs / tier / "VERSION"
        return p.read_text().strip() if p.exists() else None

    def health_cfg(self) -> dict:
        h = self.manifest.get("health") or {}
        th = h.get("thresholds")
        return {**HEALTH_DEFAULTS, **(th if isinstance(th, dict) else {}),
                **{k: v for k, v in h.items() if k in HEALTH_DEFAULTS}}


def find_proto(start: Path | None = None) -> Proto:
    p = (start or Path.cwd()).resolve()
    for d in [p, *p.parents]:
        m = d / ".specitout" / "sdd.json"
        if m.exists():
            try:
                if json.loads(m.read_text()).get("kind") == "prototype":
                    return Proto(d)
            except ValueError:
                pass
            break
    # The docs worktree: its repository's main working tree holds the manifest.
    r = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], p, check=False)
    if r.returncode == 0 and r.stdout.strip().endswith("/.git"):
        main = Path(r.stdout.strip()).parent
        m = main / ".specitout" / "sdd.json"
        if m.exists() and json.loads(m.read_text()).get("kind") == "prototype":
            return Proto(main)
    raise Refusal("not inside a VibeItOut prototype (no .specitout/sdd.json with kind prototype); "
                  "create one with `vio init --layout prototype` (the vibe-init skill)")


def dirty(cwd: Path) -> list[str]:
    # not git(): it strips the output, and with it the first line's leading status column
    out = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd).stdout
    return [ln for ln in out.splitlines() if ln.strip()]


# Never swept into an issue commit: session settings, the cost log, the run state.
NEVER_STAGED = (".claude/", ".specitout/costs.jsonl", ".specitout/run.json")


def dirty_path(ln: str) -> str:
    rel = ln[3:]
    return rel.split(" -> ", 1)[1] if " -> " in rel else rel


def selected(lines: list[str], paths: list[str] | None) -> list[str]:
    """The dirty paths an issue commit takes: under one of `paths` when given (a file or folder, relative to the
    worktree), else all of them; never NEVER_STAGED."""
    out = []
    for ln in lines:
        rel = dirty_path(ln).strip('"')
        if rel.startswith(NEVER_STAGED):
            continue
        if paths and not any(rel == q or rel.startswith(q.rstrip("/") + "/") for q in paths):
            continue
        out.append(rel)
    return out


def stage(cwd: Path, rels: list[str]) -> None:
    for i in range(0, len(rels), 200):
        git(cwd, "add", "-A", "--", *rels[i:i + 200])


@contextlib.contextmanager
def commit_lock(proto: Proto, wait: float = 30.0):
    """One lock for both worktrees' git indexes: the chat session and the runner never commit at once."""
    common = Path(git(proto.main, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    lock = common / "vibeitout-commit.lock"
    end = time.time() + wait
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()} {dt.datetime.now().isoformat(timespec='seconds')}\n".encode())
            os.close(fd)
            break
        except FileExistsError:
            if time.time() - lock.stat().st_mtime > 600:       # a crashed holder: stale after ten minutes
                lock.unlink(missing_ok=True)
                continue
            if time.time() > end:
                raise Refusal(f"another session is committing (lock {lock}); retry when it finishes")
            time.sleep(0.5)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# init --layout prototype
# ---------------------------------------------------------------------------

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


def docs_config(name: str, design: bool = False) -> dict:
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


def source_record(n: int, title: str, text: str) -> str:
    return (f"---\nid: SRC-{n}\ntitle: {json.dumps(title)}\nrecorded: {dt.date.today().isoformat()}\n---\n\n"
            + "\n".join("> " + ln for ln in text.strip().splitlines()) + "\n")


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
    docs_files[".specitout/docs.json"] = json.dumps(docs_config(a.name, design), indent=2) + "\n"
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


# ---------------------------------------------------------------------------
# run control
# ---------------------------------------------------------------------------

def queue_summary(proto: Proto) -> dict:
    ok, q = client("issues", "queue", "--project", str(proto.main), "--state", "all")
    out: dict = {}
    if ok:
        entries = q.get("entries") or q.get("queue") or []
        by: dict[str, int] = {}
        for e in entries:
            s = str(e.get("state") or e.get("status") or "?")
            by[s] = by.get(s, 0) + 1
        out["queue"] = by
        out["active"] = [{"issue": e.get("issue"), "run": e.get("run")} for e in entries
                         if str(e.get("state")) == "in-progress"]
    else:
        out["queue_error"] = q.get("error")
    ok, lst = client("issues", "list", "--project", str(proto.main), "--state", "open")
    if ok:
        labels: dict[str, int] = {}
        for i in lst.get("issues") or []:
            lab = i.get("lifecycle") or next((x for x in i.get("labels") or [] if x in LIFECYCLE), "none")
            labels[lab] = labels.get(lab, 0) + 1
        out["open"] = labels
        out["questions"] = labels.get("needs-clarification", 0)
    return out


LIFECYCLE = ("triage", "needs-clarification", "feedback-provided", "under-review", "approved", "blocked", "deferred",
             "diagnosed", "spec-gap", "ready", "in-progress", "in-review", "implemented", "verified", "spec-drift")


RUN_ACTOR = "agent:vibe-run"


def dispatch(proto: Proto, run_id: str) -> tuple[int, str | None]:
    """Planned entries (filed while nothing ran) become this run's waiting entries: (how many, error).
    Each start is a forge write in a project with a forge, so a long queue takes a while."""
    ok, d = client("issues", "dispatch", "--project", str(proto.main), "--run", run_id,
                   "--actor", os.environ.get("SPECITOUT_ACTOR") or RUN_ACTOR, timeout=900)
    return (len(d.get("started") or []), None) if ok else (0, str(d.get("error") or d)[:400])


def deps_done(proto: Proto, n: int) -> tuple[bool, list[str], dict]:
    """Whether issue n's dependencies are all done, what it waits for, and the issue itself."""
    ok, d = client("issues", "show", str(n), "--project", str(proto.main))
    if not ok:
        return False, [f"#{n} unreadable"], {}
    waiting = []
    for dep in d.get("depends_on") or []:
        proj, _, num = str(dep).rpartition("#")
        if proj and proj != proto.name:
            waiting.append(str(dep))           # another project's issue: a person decides
            continue
        ok2, d2 = client("issues", "show", num, "--project", str(proto.main))
        if not ok2 or d2.get("state") != "closed" or d2.get("state_reason") == "not_planned":
            waiting.append(f"#{num}")
    return not waiting, waiting, d.get("issue", d)


def run_next(proto: Proto, st: dict) -> dict:
    """The issue the runner takes next, or why there is none. Ends a pausing run."""
    if st.get("state") == "pausing":
        st["state"] = "stopped"
        return {"issue": None, "reason": "paused: the run has stopped"}
    if st.get("state") != "playing":
        return {"issue": None, "reason": f"the run is {st.get('state', 'stopped')}; `vio run play` first"}
    dispatched, err = dispatch(proto, st["run"])
    if err:                                    # never mistake a failed hand-off for an empty queue
        return {"issue": None, "reason": f"dispatching the planned entries failed: {err}", "dispatch_error": err}
    ok, q = client("issues", "queue", "--project", str(proto.main), "--state", "active")
    if not ok:
        return {"issue": None, "reason": f"issue client: {q.get('error')}"}
    mine = [e for e in q.get("entries") or [] if e.get("run") == st["run"]]
    held = [e for e in mine if e.get("state") == "in-progress"]
    if held:
        return {"issue": held[0]["issue"], "run": st["run"], "held": True,
                "reason": "this run already holds it: continue or recover it (vibe-queue)"}
    blocked, passed, health = [], [], None
    for e in mine:
        if e.get("state") == "waiting":
            done, waiting, issue = deps_done(proto, e["issue"])
            if not done:
                blocked.append({"issue": e["issue"], "waits_for": waiting})
                continue
            if issue.get("type") == "feature" and "refactor" not in (issue.get("labels") or []) and not st.get("allow_red"):
                health = health or code_signals(proto, proto.health_cfg())     # no test run (R-VIBE-008 C11)
                if health["status"] == "red":
                    passed.append(e["issue"])
                    continue
            return {"issue": e["issue"], "run": st["run"], "dispatched": dispatched}
    if passed:        # red code holds new features until a bug or a refactor has run; only the developer overrides
        return {"issue": None, "reason": "red health holds new features: file a refactor or run an audit first",
                "held_by_health": passed, "signals": health["red"], "blocked": blocked,
                "override": "the developer's `vio run play --allow-red`"}
    if blocked:
        return {"issue": None, "reason": "every waiting issue depends on unfinished work", "blocked": blocked}
    st["state"] = "stopped"
    return {"issue": None, "reason": "queue empty: the run has stopped"}


def cmd_run(a) -> dict:
    proto = find_proto()
    st = proto.run_state()
    now = dt.datetime.now().isoformat(timespec="seconds")
    before = st.get("state", "stopped")
    if a.op == "status":
        return {"project": proto.name, **{k: v for k, v in st.items() if k != "history"},
                **proto.versions(), "completed_since_audit": since_audit(proto), **queue_summary(proto)}
    if a.allow_red and a.op != "play":
        raise Usage("--allow-red goes with `play`")
    if st.get("frozen") and a.op == "play":
        raise Refusal(f"the prototype is frozen at {st['frozen'].get('tag')}; nothing more runs here")
    if a.op == "next":
        res = run_next(proto, st)
        if st["state"] != before:
            st["since"] = now
            st.setdefault("history", []).append({"at": now, "from": before, "to": st["state"]})
            proto.save_run(st)
        return {"project": proto.name, "state": st["state"], **res}
    if a.op == "play":
        resume = before in ("interrupted", "pausing")
        if before != "playing":
            if not (resume and st.get("run")):
                st["run"] = f"vibe-{dt.datetime.now():%Y%m%d-%H%M%S}"
                st.pop("allow_red", None)
        st["state"] = "playing"
        if a.allow_red:
            st["allow_red"] = True
        n, err = dispatch(proto, st["run"])
        res = {"resume_first": resume, "dispatched": n, **({"allow_red": True} if st.get("allow_red") else {}),
               "next": f"vio issues resume --project {proto.main}" if resume else "vio run next"}
        if err:
            res["dispatch_error"] = err
    elif a.op == "pause":
        st["state"] = "pausing" if before == "playing" else before
        res = {"next": "the current issue finishes, then the run stops" if before == "playing" else "nothing is running"}
    else:  # stop
        active = queue_summary(proto).get("active") or []
        held = [x for x in active if not st.get("run") or x.get("run") in (None, st.get("run"))]
        st["state"] = "interrupted" if (held and before in ("playing", "pausing")) else "stopped"
        res = {"held": held, "next": "interrupt the running session now (SIGINT); the next play resumes it"
               if st["state"] == "interrupted" else "nothing more runs until play"}
    st["since"] = now
    st.setdefault("history", []).append({"at": now, "from": before, "to": st["state"]})
    st["history"] = st["history"][-20:]
    proto.save_run(st)
    return {"project": proto.name, "state": st["state"], "was": before, "run": st.get("run"), **res}


# ---------------------------------------------------------------------------
# commit
# ---------------------------------------------------------------------------

def issue_refs(proto: Proto, n: int) -> tuple[list[str], str | None]:
    ok, d = client("issues", "show", str(n), "--project", str(proto.main))
    if not ok:
        return [], d.get("error")
    issue = d.get("issue", d)
    return [str(x) for x in issue.get("spec_refs") or issue.get("spec-refs") or []], None


def cmd_commit(a) -> dict:
    proto = find_proto()
    if proto.run_state().get("frozen"):
        raise Refusal("the prototype is frozen; nothing more is committed here")
    if not proto.docs.exists():
        raise Refusal(f"the docs worktree {proto.docs} is missing — `git worktree add {proto.docs} docs` in {proto.main}")
    code_paths = [rel_to(proto.main, q) for q in a.code or []]
    doc_paths = [rel_to(proto.docs, q) for q in a.docs or []]
    with commit_lock(proto):
        # one side named commits only that side (R-VIBE-012 C6): the other side's changes stay, listed
        code = [] if (doc_paths and not code_paths) else selected(dirty(proto.main), code_paths)
        if any(DOC_PATH.match(rel) for rel in code):
            raise Refusal("documentation tiers were written under main: " + ", ".join(
                rel for rel in code if DOC_PATH.match(rel)) + f" — they belong in {proto.docs}")
        b = docs_tool(proto.docs, "build")
        if b.returncode:
            raise Refusal(f"vio-docs build failed in the docs worktree: {(b.stderr or b.stdout).strip()[-500:]}")
        # named document paths take the compiled site with them (the build just rewrote it)
        doc = [] if (code_paths and not doc_paths) else selected(
            dirty(proto.docs), doc_paths + ["docs", "mkdocs.yml"] if doc_paths else None)
        if code and not doc and not a.no_doc_change:
            hint = (" — name the documents to commit with --docs PATH, " if code_paths and not doc_paths else
                    ". Update the as-built records, the implementation pages or the ledger — ")
            raise Refusal("code changed but no document did" + hint + "or pass --no-doc-change \"<reason>\"")
        if not code and not doc:
            raise Refusal("nothing to commit in either worktree")
        chk = docs_tool(proto.docs, "check")
        if chk.returncode:
            fails = [ln.strip() for ln in chk.stdout.splitlines() if "FAIL" in ln]
            raise Refusal("vio-docs check fails in the docs worktree; nothing committed: " + "; ".join(fails[:8]))
        refs, err = issue_refs(proto, a.issue)
        refs = list(dict.fromkeys(refs + (a.spec_ref or [])))
        subject = a.summary if f"#{a.issue}" in a.summary else f"{a.summary} (#{a.issue})"
        out = {"issue": a.issue, "spec_refs": refs, "check": "OK"}
        if err:
            out["issue_client"] = f"spec refs not read: {err}"
        docs_sha = None
        if doc:
            stage(proto.docs, doc)
            git(proto.docs, "commit", "-q", "-m", f"{subject}\n\nIssue: #{a.issue}"
                + "".join(f"\nSpec-Ref: {r}" for r in refs))
            docs_sha = git(proto.docs, "rev-parse", "HEAD")
            out["docs_commit"] = docs_sha
        if code:
            trailers = [f"Issue: #{a.issue}"] + ([f"Docs: {docs_sha}"] if docs_sha else []) + [f"Spec-Ref: {r}" for r in refs]
            if a.no_doc_change and not docs_sha:
                trailers.append(f"No-Doc-Change: {a.no_doc_change}")
            if a.refactor:
                trailers.append("Refactor: yes")
            stage(proto.main, code)
            git(proto.main, "commit", "-q", "-m", f"{subject}\n\n" + "\n".join(trailers))
            out["code_commit"] = git(proto.main, "rev-parse", "HEAD")
        out["versions"] = proto.versions()
        left = [dirty_path(ln) for w in (proto.main, proto.docs) for ln in dirty(w)
                if not dirty_path(ln).startswith(NEVER_STAGED)]
        if left:
            out["left_uncommitted"] = left[:20]
        return out


def rel_to(root: Path, q: str) -> str:
    """A --code/--docs path as the worktree's git sees it: absolute paths under the worktree, or relative ones."""
    p = Path(q)
    if p.is_absolute():
        try:
            return p.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            raise Refusal(f"{q} is not inside {root}")
    return p.as_posix()


# ---------------------------------------------------------------------------
# health
# ---------------------------------------------------------------------------

def commits(cwd: Path, rng: str | None = None, names: bool = False) -> list[dict]:
    args = ["log", "--format=%x1e%H%x00%s%x00%B%x00", *(["--name-only"] if names else []), *([rng] if rng else [])]
    r = run(["git", *args], cwd, check=False)
    out = []
    for rec in r.stdout.split("\x1e")[1:]:
        parts = rec.split("\x00")
        files = [f for f in (parts[3] if len(parts) > 3 else "").splitlines() if f.strip()]
        out.append({"sha": parts[0], "subject": parts[1], "body": parts[2], "files": files})
    return out


def since_audit(proto: Proto) -> int:
    mark = (proto.run_state().get("last_audit") or {}).get("head")
    rng = f"{mark}..HEAD" if mark and run(["git", "cat-file", "-e", mark], proto.main, check=False).returncode == 0 else None
    return sum(1 for c in commits(proto.main, rng) if re.search(r"^Issue: #\d+", c["body"], re.M))


def text_lines(p: Path) -> list[str] | None:
    try:
        if p.stat().st_size > 2_000_000:
            return None
        raw = p.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", "replace").splitlines()


def duplicates(files: dict[str, list[str]], window: int) -> tuple[int, list[str]]:
    """Duplicated blocks by normalized-line hashing: runs of `window` consecutive meaningful lines that
    occur in more than one place. Each duplicated run counts once per copy."""
    norm: dict[str, list[tuple[int, str]]] = {}
    for f, lines in files.items():
        keep = []
        for i, ln in enumerate(lines, 1):
            s = re.sub(r"\s+", " ", ln.strip())
            if len(s) >= 4 and re.search(r"\w", s):
                keep.append((i, s))
        norm[f] = keep
    where: dict[str, list[tuple[str, int]]] = {}
    for f, keep in norm.items():
        for k in range(len(keep) - window + 1):
            h = hashlib.sha1("\n".join(s for _, s in keep[k:k + window]).encode()).hexdigest()
            where.setdefault(h, []).append((f, k))
    dup = {h for h, locs in where.items() if len(locs) > 1}
    runs, examples = 0, []
    for f, keep in norm.items():
        prev = None
        for k in range(len(keep) - window + 1):
            h = hashlib.sha1("\n".join(s for _, s in keep[k:k + window]).encode()).hexdigest()
            if h in dup and (prev is None or k != prev + 1):
                runs += 1
                if len(examples) < 5:
                    examples.append(f"{f}:{keep[k][0]}")
            prev = k if h in dup else None
    return runs, examples


def code_signals(proto: Proto, cfg: dict, run_tests: bool = False) -> dict:
    """The code signals of R-VIBE-014 alone and their status (`code_status`). `vio run next` asks for this
    without the test run (R-VIBE-008 C11)."""
    tracked = [f for f in git(proto.main, "ls-files").splitlines() if f]
    code = {}
    for f in tracked:
        if Path(f).suffix.lower() in CODE_EXT:
            lines = text_lines(proto.main / f)
            if lines is not None:
                code[f] = lines
    tests = [f for f in code if TEST_RE.search(f)]
    src = [f for f in code if f not in tests]
    recent = commits(proto.main, f"-{cfg['churn_window']}", names=True)
    churn: dict[str, int] = {}
    for c in recent:
        for f in c["files"]:
            if f in code:
                churn[f] = churn.get(f, 0) + 1
    need = max(cfg["churn_hot_min"], int(len(recent) * cfg["churn_hot_share"] + 0.999))
    hot = [f"{f} ({n} of last {len(recent)} commits)" for f, n in sorted(churn.items(), key=lambda x: -x[1]) if n >= need]
    limits = cfg.get("large_file_limits") or {}   # {glob: lines}: a larger limit for files that are large by nature

    def limit(f: str) -> int:
        return max([int(n) for g, n in limits.items() if fnmatch.fnmatchcase(f, g)], default=cfg["large_file_lines"])
    large = sorted(([f, len(ls)] for f, ls in code.items() if len(ls) > limit(f)), key=lambda x: -x[1])
    dups, dup_ex = duplicates({f: code[f] for f in src}, int(cfg["dup_window"]))
    todo = sum(len(re.findall(r"\b(TODO|FIXME|XXX|HACK)\b", ln)) for ls in code.values() for ln in ls)
    test_info: dict = {"files": len(tests), "source_files": len(src),
                       "ratio": round(len(tests) / len(src), 2) if src else None}
    if run_tests:
        cmd = (proto.manifest.get("implementation") or {}).get("test")
        if cmd:
            r = subprocess.run(cmd, shell=True, cwd=proto.main, capture_output=True, text=True, timeout=1800)
            test_info["run"] = {"command": cmd, "passed": r.returncode == 0, "tail": (r.stdout + r.stderr).strip()[-300:]}
        else:
            test_info["run"] = {"command": None, "passed": None}
    amber, red = [], []
    if hot:
        amber.append(f"{len(hot)} churn hot spot(s): refactor candidates")
    if len(large) >= cfg["large_red"]:
        red.append(f"{len(large)} files over their line limit ({cfg['large_file_lines']} unless large_file_limits says otherwise)")
    elif large:
        amber.append(f"{len(large)} file(s) over their line limit")
    if dups >= cfg["dup_red"]:
        red.append(f"{dups} duplicated blocks")
    elif dups >= cfg["dup_amber"]:
        amber.append(f"{dups} duplicated blocks")
    if todo >= cfg["todo_red"]:
        red.append(f"{todo} TODO/FIXME markers")
    elif todo >= cfg["todo_amber"]:
        amber.append(f"{todo} TODO/FIXME markers")
    if len(src) >= 5 and (test_info["ratio"] or 0) < cfg["test_ratio_min"]:
        amber.append(f"few test files ({len(tests)} for {len(src)} source files)")
    if (test_info.get("run") or {}).get("passed") is False:
        red.append("tests fail")
    return {"hot": hot, "large": large, "dups": dups, "dup_ex": dup_ex, "todo": todo, "tests": test_info, "src": src,
            "amber": amber, "red": red, "status": "red" if red else "amber" if amber else "green"}


def cmd_health(a) -> dict:
    proto = find_proto()
    cfg = proto.health_cfg()
    cs = code_signals(proto, cfg, a.run_tests)
    src = cs["src"]
    allc = commits(proto.main, names=True)
    cited = {f for c in allc if re.search(r"^Spec-Ref: ", c["body"], re.M) for f in c["files"]}
    uncited = sorted(f for f in src if f not in cited)
    last_ref = next((i for i, c in enumerate(allc) if re.search(r"^Refactor: yes", c["body"], re.M)), None)
    issue_commits = [c for c in allc if re.search(r"^Issue: #\d+", c["body"], re.M)]
    since_ref = sum(1 for c in allc[: last_ref if last_ref is not None else len(allc)]
                    if re.search(r"^Issue: #\d+", c["body"], re.M))
    suspects, unstable, untested = None, [], []
    if proto.docs.exists():
        r = docs_tool(proto.docs, "suspects")
        m = re.search(r"#\s*(\d+) suspect", r.stdout)
        suspects = int(m.group(1)) if m else None
        counts: dict[str, int] = {}
        for tier in proto.item_tiers:
            for p in (proto.docs / tier).rglob("CR-*.md"):
                if ".draft" not in p.parts:
                    counts[p.parent.name] = counts.get(p.parent.name, 0) + 1
        unstable = sorted(([i, n] for i, n in counts.items() if n >= cfg["unstable_changes"]), key=lambda x: -x[1])
        # requirements without a test case: every requirement needs TC-n files (as-built ones included)
        for req in (proto.docs / "specification" / "requirements").glob("R-*/requirement.md"):
            fm = req.read_text().split("---")[1] if req.read_text().startswith("---") else ""
            if re.search(r"^status: (retired|removed)", fm, re.M):
                continue
            if not any(req.parent.glob("TC-*.md")):
                untested.append(req.parent.name)
    sa = since_audit(proto)
    amber, red, advice = list(cs["amber"]), list(cs["red"]), []
    if sa >= 2 * cfg["audit_every"]:
        advice.append(f"audit overdue ({sa} issues since the last)")
    elif sa >= cfg["audit_every"]:
        advice.append(f"audit due ({sa} issues)")
    amber += advice
    # Document signals are information in a prototype (vibe-flow: the code is the truth; the documents are brought
    # in line with it at the audit). They are amber at most and never stop the queue.
    docs_amber = []
    if suspects:
        docs_amber.append(f"{suspects} suspect citation(s): documents behind the code; the next audit settles them "
                          "(vio-docs repin --all after review)")
    if len(untested) >= cfg["untested_amber"]:
        docs_amber.append(f"{len(untested)} requirement(s) without test cases: backfill TC-n files")
    if unstable:
        docs_amber.append(f"{len(unstable)} unstable item(s) (≥{cfg['unstable_changes']} change records)")
    amber += docs_amber
    advice += cs["amber"] + cs["red"] + docs_amber
    last = proto.run_state().get("last_audit") or {}
    audit_due = sa >= cfg["audit_every"] or RANK[cs["status"]] > RANK[last.get("code_status") or "green"]
    status = "red" if red else "amber" if amber else "green"
    out = {"project": proto.name, "since_audit": sa, "since_refactor": since_ref, "issues_committed": len(issue_commits),
           "churn_hot": cs["hot"], "large_files": cs["large"], "duplicate_blocks": cs["dups"],
           "duplicate_examples": cs["dup_ex"], "todo": cs["todo"], "tests": cs["tests"], "suspects": suspects, "unstable_items": unstable,
           "untested_requirements": sorted(untested), "uncited_files": len(uncited),
           "code_status": cs["status"], "audit_due": audit_due, "status": status, "advice": "; ".join(advice) or "nothing to do"}
    if a.mark_audit:
        st = proto.run_state()
        st["last_audit"] = {"at": dt.datetime.now().isoformat(timespec="seconds"),
                            "head": git(proto.main, "rev-parse", "HEAD"), "status": status,
                            "code_status": cs["status"]}
        proto.save_run(st)
        out["audit_marked"] = st["last_audit"]
    return out


# ---------------------------------------------------------------------------
# graduate
# ---------------------------------------------------------------------------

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
                 if ln.strip() and not ln.lstrip().startswith(("maturity:", "#")) and "coverage warning" not in ln and ln.strip() != "design:"]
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


# ---------------------------------------------------------------------------
# Hooks (Claude Code): the prototype's own guard and its session-start line. Never fail a session.
# ---------------------------------------------------------------------------

def hook(event: str) -> None:
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    try:
        proto = find_proto(Path(ev.get("cwd") or "."))
    except Exception:
        return
    try:
        if event == "session-start":
            st = proto.run_state()
            line = (f"VibeItOut prototype {proto.name}: run {st.get('state', 'stopped')}"
                    + (f" (frozen {st['frozen']['tag']})" if st.get("frozen") else "")
                    + "".join(f", {t} {v}" for t, v in proto.versions().items()) + ", "
                    f"docs worktree {proto.docs}. Prompts go through vibe-change; `vio run status` for the queue.")
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}}))
        elif event == "pre-tool":
            inp = ev.get("tool_input") or {}
            fp = inp.get("file_path") or inp.get("notebook_path") or inp.get("path")
            if ev.get("tool_name") not in ("Edit", "Write", "MultiEdit", "NotebookEdit") or not fp:
                return
            path = Path(fp).resolve()
            reason = None
            if proto.run_state().get("frozen") and (proto.main in path.parents or proto.docs in path.parents):
                reason = "the prototype is frozen (graduation); it is read-only now"
            elif proto.main in path.parents and DOC_PATH.match(path.relative_to(proto.main).as_posix()):
                reason = (f"documentation lives on the docs worktree, not main: edit "
                          f"{proto.docs / path.relative_to(proto.main)}")
            elif proto.docs in path.parents:
                rel = path.relative_to(proto.docs).as_posix()
                if not re.match(r"^(definition|design|specification|implementation)/|^site\.yml$|^\.specitout/|^\.gitignore$", rel):
                    reason = (f"{rel} is not documentation; source code lives on main at {proto.main / rel}")
            if reason:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                         "permissionDecisionReason": "VibeItOut: " + reason}}))
    except Exception as e:                      # the hook is never why a session fails
        print(f"vibeitout hook: {e}", file=sys.stderr)


# ---------------------------------------------------------------------------

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Usage(message)


def parser() -> Parser:
    ap = Parser(prog="vio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    s = sub.add_parser("init", help="a prototype repository with its docs worktree and issues branch")
    s.add_argument("--name", required=True); s.add_argument("--layout", required=True, choices=["prototype"])
    s.add_argument("--dir", required=True); s.add_argument("--forge", default="none")
    s.add_argument("--impl-kind", choices=["app", "library", "cli", "service", "other"]); s.add_argument("--lang")
    s.add_argument("--platform"); s.add_argument("--framework"); s.add_argument("--targets"); s.add_argument("--deps")
    s.add_argument("--template"); s.add_argument("--bundle-prefix"); s.add_argument("--no-scaffold", action="store_true")
    s.add_argument("--description"); s.add_argument("--description-file"); s.add_argument("--apply", action="store_true")
    s.add_argument("--design", choices=["auto", "yes", "no"], default="auto",
                   help="a design tier (P79); auto: yes unless --impl-kind is library, cli or service")
    s.add_argument("--existing", action="store_true",
                   help="adopt the existing repository at --dir: write only the manifest, CLAUDE.md (appended), "
                        "settings (merged) and .gitignore on its current branch, and add the docs worktree beside it")
    s.add_argument("--build", help="the build command (overrides the template's)")
    s.add_argument("--test", help="the test command (overrides the template's)")
    s = sub.add_parser("run", help="run control: play, pause, stop, status")
    s.add_argument("op", choices=["play", "pause", "stop", "status", "next"])
    s.add_argument("--allow-red", action="store_true", help="with play: the developer lets this run take features while health is red")
    s = sub.add_parser("commit", help="the docs commit, then the linked code commit")
    s.add_argument("issue", type=int); s.add_argument("--summary", required=True)
    s.add_argument("--no-doc-change", metavar="REASON"); s.add_argument("--spec-ref", action="append")
    s.add_argument("--refactor", action="store_true")
    s.add_argument("--code", action="append", metavar="PATH",
                   help="commit only these code paths (files or folders); repeatable. Alone, no document is committed. "
                        "Default (neither option): every changed file")
    s.add_argument("--docs", action="append", metavar="PATH",
                   help="commit only these document paths (item folders, pages); repeatable. The compiled site "
                        "goes with them. Alone, no code is committed. Default (neither option): every changed file")
    s = sub.add_parser("health", help="decay signals; green, amber or red")
    s.add_argument("--run-tests", action="store_true"); s.add_argument("--mark-audit", action="store_true")
    s = sub.add_parser("graduate", help="readiness, freeze, SpecItOut repositories")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true"); g.add_argument("--freeze", action="store_true"); g.add_argument("--to")
    s.add_argument("--name"); s.add_argument("--layout", choices=["federated", "consolidated", "standalone"])
    s.add_argument("--run-tests", action="store_true"); s.add_argument("--apply", action="store_true")
    s.add_argument("--known-gap", action="append", help="with --freeze: a readiness point the developer accepts (repeatable)")
    for f in ("--impl-kind", "--lang", "--platform", "--framework", "--targets", "--deps", "--template"):
        s.add_argument(f)
    s = sub.add_parser("hook"); s.add_argument("event", choices=["session-start", "pre-tool"])
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["hook"]:
        hook(argv[1] if len(argv) > 1 else "")
        return 0
    try:
        a = parser().parse_args(argv)
        res = {"init": cmd_init, "run": cmd_run, "commit": cmd_commit, "health": cmd_health,
               "graduate": cmd_graduate}[a.cmd](a)
        emit(res)
        return 0
    except Usage as e:
        emit({"error": str(e)})
        return 2
    except Refusal as e:
        emit({"error": str(e)})
        return 1
    except SystemExit as e:                      # --help, or a copied script's SystemExit(message)
        if isinstance(e.code, str):
            emit({"error": e.code})
            return 1
        return e.code or 0


if __name__ == "__main__":
    sys.exit(main())
