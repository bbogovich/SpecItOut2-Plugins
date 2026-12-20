#!/usr/bin/env python3
"""VibeItOut commands of `vio` (proposal P71): the prototype repository, run control, linked commits,
health and graduation.

    vio init --name N --layout prototype --dir D [--impl-kind K --lang L --platform P,.. --framework F
             --targets T,.. --deps a,b --template ID --bundle-prefix P --no-scaffold] [--forge F]
             [--description TEXT | --description-file F] [--design auto|yes|no] [--mockup-pack ID] [--existing]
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

Layout: this file holds run control, `commit`, the hooks and the parser; vibe_init.py, vibe_health.py and
vibe_graduate.py hold the other command families, vibe_common.py the plumbing they share.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

from vibe_common import Proto, Refusal, Usage, client, dirty, docs_tool, emit, find_proto, git
from vibe_graduate import cmd_graduate
from vibe_health import cmd_health, code_signals, since_audit
from vibe_init import cmd_init

DOC_PATH = re.compile(r"^(definition|design|specification|implementation)/")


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
    s.add_argument("--mockup-pack", help="the mockitdown design pack a new design tier names (default base; R-LIFE-029)")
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
