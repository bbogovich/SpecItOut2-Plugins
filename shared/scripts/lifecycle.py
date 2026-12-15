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
import json
import os
import re
import subprocess
import sys
import types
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
# where the documents are (used by the change workflow and the context bundle)
# ---------------------------------------------------------------------------

def tier_roots(proj: Path) -> list[Path]:
    return [Path(t["repository"]) for t in env(proj)["tiers"].values() if (Path(t["repository"]) / ".specitout/docs.json").exists()] or [proj]


def docs_root(proj: Path) -> Path:
    """Where the project's documents are: the project, or (a prototype) its docs worktree."""
    return tier_roots(proj)[0]


def is_prototype(proj: Path) -> bool:
    return "prototype" in env(proj)["kind"]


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
# the commands split out of this file; every name stays importable as lifecycle.<name>
# ---------------------------------------------------------------------------

sys.path.insert(0, str(Path(__file__).resolve().parent))   # the sibling modules, also when loaded by path
_stand_in = "lifecycle" not in sys.modules                # run as a script or loaded by path: they still
if _stand_in:                                              # import the helpers above from `lifecycle`
    sys.modules["lifecycle"] = types.ModuleType("lifecycle")
    sys.modules["lifecycle"].__dict__.update({k: v for k, v in globals().items() if not k.startswith("__")})
from lifecycle_init import *  # noqa: E402,F401,F403
from lifecycle_init import DOC_TIERS, LAYOUTS, cmd_init  # noqa: E402
from lifecycle_change import *  # noqa: E402,F401,F403
from lifecycle_change import cmd_change, cmd_handoff, cmd_reconcile  # noqa: E402
from lifecycle_sources import *  # noqa: E402,F401,F403
from lifecycle_sources import _xlsx, _xml_paras, cmd_source  # noqa: E402,F401
if _stand_in:
    del sys.modules["lifecycle"]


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
