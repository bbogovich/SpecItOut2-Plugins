"""`sio` — the SpecItOut issue and spec client (process/clients.md).

Output contract: exactly one JSON document on stdout per invocation; diagnostics only on
stderr; a non-zero exit carries {"error": ...} on stdout. That holds for argument errors
too — argparse would otherwise print usage to stderr and leave stdout empty, which an
agent parsing the output would read as a successful empty result.

    python3 -m specitout.sio issues list
    python3 -m specitout.sio notes list --page app/monitoring.md
    python3 -m specitout.sio spec changes 1.0.0 1.1.0
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .config import load_config
from .issues import api
from .issues import commits
from .issues import model
from .issues import workqueue
from .issues.model import IssueError
from .spec import client as spec


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def _emit(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2 if os.environ.get("SIO_PRETTY") else None))
    sys.stdout.write("\n")


def _body(value: str | None, file: str | None = None) -> str | None:
    if file:
        with open(file, encoding="utf-8") as fh:
            return fh.read()
    if value == "-":
        return sys.stdin.read()
    return value


def _links(values: list[str] | None) -> list[dict]:
    out = []
    for v in values or []:
        rel, sep, target = v.partition(":")
        if not sep or not rel or not target:
            raise UsageError(f"--link must be rel:target (e.g. filed-from:SpecItOut#12), got {v!r}")
        out.append({"rel": rel, "target": target})
    return out


def _anchor(value: str | None) -> dict | None:
    if value is None:
        return None
    try:
        return json.loads(value)
    except ValueError as err:
        raise UsageError(f"--anchor-json is not valid JSON: {err}") from None


def _config_path():
    from .config import resolve_config_path
    return resolve_config_path()


def build_parser() -> argparse.ArgumentParser:
    p = _Parser(prog="sio", description="SpecItOut issue and spec client. All output is JSON.")
    top = p.add_subparsers(dest="group", required=True, parser_class=_Parser)

    # ── config ──
    cfgp = top.add_parser("config", help="the shared configuration in ~/.claude/specitout.json")
    cfgp.add_argument("--set-token", metavar="BACKEND=TOKEN",
                      help="store a forge API token (gitea|github). Written to the global "
                           "config with mode 0600, never to a project's sdd.json, which is "
                           "committed. An empty value removes it.")
    cfgp.add_argument("--show-tokens", action="store_true",
                      help="which backends have a token stored (never the token itself)")

    # ── issues ──
    iss = top.add_parser("issues", help="issues across local, GitHub and Gitea backends")
    isub = iss.add_subparsers(dest="cmd", required=True, parser_class=_Parser)

    def common(sp, write=False, run=False):
        sp.add_argument("--project", help="project path or name (default: current directory)")
        if write:
            sp.add_argument("--actor", default=os.environ.get("SPECITOUT_ACTOR"),
                            help="human:<name> or agent:<name> (default: $SPECITOUT_ACTOR)")
        if run:
            # Identifies the caller as the run holding this issue's queue entry, so the run
            # doing the work is not locked out by its own claim (R-ISSUE-017).
            sp.add_argument("--run", default=os.environ.get("SPECITOUT_RUN"),
                            help="the queue run this call belongs to (default: $SPECITOUT_RUN)")

    sp = isub.add_parser("list"); common(sp)
    sp.add_argument("--workspace"); sp.add_argument("--state", default="open", choices=["open", "closed", "all"])
    sp.add_argument("--label"); sp.add_argument("--type", dest="issue_type")
    sp.add_argument("--spec-ref"); sp.add_argument("--text"); sp.add_argument("--limit", type=int, default=200)
    sp.add_argument("--priority", choices=list(model.PRIORITIES))
    sp.add_argument("--anchor-page", help="only issues anchored to this spec page, each with its anchor")
    sp.add_argument("--sync", dest="sync_state", choices=["pending", "conflicted"],
                    help="only issues with writes not yet pushed, or with a sync conflict (R-ISSUE-025)")

    sp = isub.add_parser("labels", help="the project's declared topical labels, and its kind's lifecycle labels")
    common(sp)
    sp.add_argument("--provision", action="store_true",
                    help="create the labels this project needs on its forge (idempotent)")
    sp.add_argument("--dry-run", action="store_true", help="with --provision: report, create nothing")

    sp = isub.add_parser("show"); common(sp); sp.add_argument("id", type=int)
    sp.add_argument("--full", action="store_true", help="include the body and the comment thread")

    sp = isub.add_parser("comments"); common(sp); sp.add_argument("id", type=int)

    sp = isub.add_parser("create"); common(sp, write=True)
    sp.add_argument("--title", required=True); sp.add_argument("--type", dest="issue_type", required=True)
    sp.add_argument("--body", default=""); sp.add_argument("--body-file")
    sp.add_argument("--label", action="append", default=[]); sp.add_argument("--spec-ref", action="append", default=[])
    sp.add_argument("--spec-version"); sp.add_argument("--milestone")
    sp.add_argument("--link", action="append", default=[], help="rel:target, e.g. filed-from:SpecItOut#12 or relates-to:vault:Memory/x.md")
    sp.add_argument("--anchor-json", help="where in the spec the issue was raised: {page, heading-path, "
                                          "block: {type, index}, quote, spec-version} — docs-commit "
                                          "in place of spec-version on an implementation site")
    sp.add_argument("--priority", choices=list(model.PRIORITIES))
    sp.add_argument("--depends-on", action="append", default=[], dest="depends_on",
                    help="an issue this one waits on: <id> or <project>#<id> (repeatable)")

    sp = isub.add_parser("comment"); common(sp, write=True); sp.add_argument("id", type=int)
    sp.add_argument("--body"); sp.add_argument("--body-file")

    sp = isub.add_parser("label"); common(sp, write=True, run=True); sp.add_argument("id", type=int)
    sp.add_argument("--set", dest="set_label", help="replace the lifecycle label")
    sp.add_argument("--add", action="append", default=[], help="add a topical label")
    sp.add_argument("--remove", action="append", default=[], help="remove a topical label")

    sp = isub.add_parser("edit"); common(sp, write=True, run=True); sp.add_argument("id", type=int)
    sp.add_argument("--title"); sp.add_argument("--assignee", action="append")
    sp.add_argument("--milestone"); sp.add_argument("--body", help="humans only"); sp.add_argument("--body-file")
    sp.add_argument("--spec-ref", action="append", dest="spec_ref",
                    help="replace the spec references (repeatable); agents may set these")
    sp.add_argument("--spec-version")
    sp.add_argument("--priority", choices=list(model.PRIORITIES) + ["none"],
                    help="set the priority, or 'none' to clear it")
    sp.add_argument("--depends-on", action="append", dest="depends_on",
                    help="replace the dependencies (repeatable): <id> or <project>#<id>; "
                         "pass an empty value to clear them")

    sp = isub.add_parser("edit-comment", help="humans only"); common(sp, write=True)
    sp.add_argument("id", type=int); sp.add_argument("comment", type=int)
    sp.add_argument("--body"); sp.add_argument("--body-file")

    sp = isub.add_parser("close"); common(sp, write=True, run=True); sp.add_argument("id", type=int)
    sp.add_argument("--reason", required=True, choices=["completed", "not_planned"])

    sp = isub.add_parser("reopen"); common(sp, write=True, run=True); sp.add_argument("id", type=int)

    # ── the work queue (R-ISSUE-015..018) ──
    sp = isub.add_parser("queue", help="the project's work queue, in order, history included")
    common(sp); sp.add_argument("--state", choices=list(workqueue.FILTERS),
                                help="filter by entry state; 'active' means waiting or in-progress")
    sp.add_argument("--check", action="store_true",
                    help="flag open implementation issues whose label contradicts their commit "
                         "indicator (R-ISSUE-029)")
    sp.add_argument("--indicator", choices=list(commits.FILTERS),
                    help="with --check: list only issues with commits, without, or contradicting")

    sp = isub.add_parser("enqueue", help="trigger an action on one or more issues, as one run")
    common(sp, write=True); sp.add_argument("id", type=int, nargs="+")
    sp.add_argument("--action", required=True, choices=list(workqueue.ACTIONS))
    # Without --run a new run is minted that names no owner: this process exits as soon as
    # it returns, so its pid would make the entries read stale while a session works them
    # (R-ISSUE-018). A long-lived owner — the app — passes its own, liveness-checkable id.
    sp.add_argument("--run", default=os.environ.get("SPECITOUT_RUN"),
                    help="claim the entries for an existing run (default: $SPECITOUT_RUN, else a new run)")
    sp.add_argument("--plan", action="store_true",
                    help="add planned entries with no run; nothing is handed off (R-ISSUE-030)")

    sp = isub.add_parser("dispatch", help="start planned entries: re-check each gate, one run per "
                                          "role, set waiting (R-ISSUE-030)")
    common(sp, write=True); sp.add_argument("id", type=int, nargs="*",
                                            help="the planned entries to start (default: all of them)")
    sp.add_argument("--run", help="comma-separated runs, one per role, assigned in the order the "
                                  "roles first appear (default: new runs)")

    sp = isub.add_parser("start", help="mark this run's entry in-progress")
    common(sp, write=True); sp.add_argument("id", type=int)
    sp.add_argument("--run", default=os.environ.get("SPECITOUT_RUN"),
                    required="SPECITOUT_RUN" not in os.environ,
                    help="the run that owns the entry (default: $SPECITOUT_RUN)")

    sp = isub.add_parser("finish", help="leave this run's entry done or failed")
    common(sp, write=True); sp.add_argument("id", type=int)
    sp.add_argument("--run", default=os.environ.get("SPECITOUT_RUN"),
                    required="SPECITOUT_RUN" not in os.environ,
                    help="the run that owns the entry (default: $SPECITOUT_RUN)")
    sp.add_argument("--result", required=True, choices=list(workqueue.RESULTS))
    sp.add_argument("--outcome", help="set this outcome label and finish the entry in the same "
                    "write (R-ISSUE-018), e.g. in-review, under-review, applied")

    sp = isub.add_parser("cancel", help="cancel an issue's active or planned entry, or a whole run")
    common(sp, write=True); sp.add_argument("id", type=int, nargs="?")
    sp.add_argument("--run", help="cancel every active entry of this run instead")
    sp.add_argument("--reason", help="added to the comment left on each affected issue")

    sp = isub.add_parser("forge", help="the project's forge choice and what the origin remote points at")
    common(sp, write=True)
    sp.add_argument("--decline", action="store_true",
                    help="keep issues local and record that choice (forgeChoice: declined in sdd.json)")
    sp.add_argument("--create", choices=["github", "gitea"],
                    help="with no origin remote: create the repository with gh or gt, push, and use it")
    sp.add_argument("--owner", help="with --create: the account or organization (default: the signed-in user)")
    sp.add_argument("--name", help="with --create: the repository name (default: the folder name)")
    vis = sp.add_mutually_exclusive_group()
    vis.add_argument("--private", dest="private", action="store_true", default=True)
    vis.add_argument("--public", dest="private", action="store_false")
    sp.add_argument("--host", help="with --create: the forge instance, when the CLI is signed in to several")
    sp.add_argument("--description")
    sp.add_argument("--api-base", help=argparse.SUPPRESS)
    sp = isub.add_parser("migrate", help="move a local issue store onto a forge with the same numbers, "
                                         "then name the forge in sdd.json (dry run without --apply)")
    common(sp, write=True)
    sp.add_argument("--to", choices=["github", "gitea"], help="default: the forge the origin remote is on")
    sp.add_argument("--owner"); sp.add_argument("--repo")
    sp.add_argument("--api-base", help="Gitea's API base, e.g. http://gitea.lan:3000/api/v1")
    sp.add_argument("--apply", action="store_true", help="create the issues on the forge")

    sp = isub.add_parser("resume", help="report the first unfinished entry, in order")
    common(sp)

    sp = isub.add_parser("sync", help="two-way sync with the project's forge (R-ISSUE-024); a local "
                                      "project is reindexed from its branch")
    common(sp); sp.add_argument("--workspace")
    mode = sp.add_mutually_exclusive_group()
    mode.add_argument("--reindex", action="store_true", help="rebuild the index from branches only, no network")
    mode.add_argument("--pull-only", action="store_true",
                      help="take the forge's changes and push nothing, for diagnosis")
    mode.add_argument("--status", action="store_true",
                      help="each project's last sync, error, and pending and conflicted counts; no network")

    # ── notes ──
    nts = top.add_parser("notes", help="per-page notes on a project's documentation site (not issues)")
    nsub = nts.add_subparsers(dest="cmd", required=True, parser_class=_Parser)

    sp = nsub.add_parser("list"); common(sp); sp.add_argument("--page", required=True)

    sp = nsub.add_parser("add"); common(sp, write=True); sp.add_argument("--page", required=True)
    sp.add_argument("--anchor-json", required=True); sp.add_argument("--body"); sp.add_argument("--body-file")

    sp = nsub.add_parser("promote"); common(sp, write=True); sp.add_argument("id", type=int)
    sp.add_argument("--type", dest="issue_type", required=True, choices=list(model.PROMOTE_TYPES),
                    help="a spec type in a specification project; bug on an implementation site")
    sp.add_argument("--title", required=True); sp.add_argument("--label", action="append", default=[])

    sp = nsub.add_parser("edit", help="always refused: a note is written once; add a new note instead")
    common(sp, write=True); sp.add_argument("id", type=int); sp.add_argument("--body"); sp.add_argument("--body-file")

    # ── docs (an implementation site, R-DOC-012) ──
    dcs = top.add_parser("docs", help="one section of one page of an implementation site, from its docs branch")
    dsub = dcs.add_subparsers(dest="cmd", required=True, parser_class=_Parser)
    sp = dsub.add_parser("page", help="a page relative to the docs branch's docs/, or one section of it")
    sp.add_argument("page"); sp.add_argument("--section", help="the heading whose section to return")
    sp.add_argument("--ref", help="the docs-commit to read at (default: the docs branch tip)")
    sp.add_argument("--project", help="project path (default: current directory)")

    # ── spec ──
    spc = top.add_parser("spec", help="retrieve only the parts of the specification you need")
    ssub = spc.add_subparsers(dest="cmd", required=True, parser_class=_Parser)

    def spec_common(sp):
        sp.add_argument("--spec", help="specification docs/ directory (default: from .specitout/sdd.json)")
        sp.add_argument("--project", help="project whose sdd.json names the spec")
        sp.add_argument("--ref", metavar="NAME",
                        help="read a reference specification the project declares under `references` "
                             "(also written as NAME:<R-ID> or NAME:<page>)")

    sp = ssub.add_parser("version"); spec_common(sp)
    sp = ssub.add_parser("references", help="the project's reference specifications, resolved")
    sp.add_argument("--project", help="project whose sdd.json declares them")
    sp = ssub.add_parser("changes"); spec_common(sp); sp.add_argument("from_v"); sp.add_argument("to_v")
    sp = ssub.add_parser("pages", help="every specification page, with its area and requirement IDs")
    spec_common(sp); sp.add_argument("--area")
    sp = ssub.add_parser("page"); spec_common(sp); sp.add_argument("path"); sp.add_argument("--section")
    sp = ssub.add_parser("requirement"); spec_common(sp); sp.add_argument("rid")
    sp = ssub.add_parser("search"); spec_common(sp); sp.add_argument("term")
    sp.add_argument("--area", choices=["app", "process", "meta"])
    return p


def run(argv: list[str]) -> tuple[int, dict]:
    args = build_parser().parse_args(argv)
    if args.group == "config":
        from .config import set_token
        if args.set_token:
            if "=" not in args.set_token:
                return 2, {"error": "expected --set-token BACKEND=TOKEN, e.g. gitea=<token>"}
            kind, _, token = args.set_token.partition("=")
            kind = kind.strip().lower()
            if kind not in ("gitea", "github"):
                return 2, {"error": f"unknown backend {kind!r}; expected gitea or github"}
            return 0, set_token(kind, token)
        cfg = load_config({})
        return 0, {"config": str(_config_path()),
                   "backends_with_tokens": sorted(k for k, v in (cfg.get("tokens") or {}).items() if v),
                   "vault": cfg.get("vault"), "db": cfg.get("db")}
    if args.group == "docs":
        from .docs import client as docs
        from .issues import gitops
        repo = gitops.toplevel(Path(os.path.expanduser(args.project or os.getcwd())))
        out = docs.page(repo, args.page, section=args.section, ref=args.ref)
        return 0, {"project": str(repo), **out}
    if args.group == "spec":
        if args.cmd == "references":
            return 0, spec.references(args.project)
        # A reference specification (R-WS-007) is named by --ref, or by a `<Name>:` prefix on
        # the requirement or page; either resolves through the project's `references`.
        alias = args.ref
        target = getattr(args, "rid", None) or getattr(args, "path", None)
        if target is not None:
            prefixed, rest = spec.split_alias(target)
            if prefixed:
                if alias and alias != prefixed:
                    return 2, {"error": f"--ref {alias} contradicts the {prefixed}: prefix"}
                alias = prefixed
                if args.cmd == "requirement":
                    args.rid = rest
                else:
                    args.path = rest
        reference = None
        if alias:
            if args.spec:
                return 2, {"error": "--spec and a reference specification name cannot be combined"}
            root, reference = spec.resolve_reference(alias, args.project)
        else:
            root = spec.resolve_spec_dir(args.spec, args.project)
        if args.cmd == "version":
            out = spec.version(root)
        elif args.cmd == "changes":
            out = spec.changes(root, args.from_v, args.to_v)
        elif args.cmd == "pages":
            out = spec.pages(root, area=args.area)
        elif args.cmd == "page":
            out = spec.page(root, args.path, args.section)
        elif args.cmd == "requirement":
            out = spec.requirement(root, args.rid)
        else:
            out = spec.search(root, args.term, args.area)
        if reference:
            out = {"reference": reference, **out}
        return 0, out

    ctx = api.Context(load_config())
    try:
        c, pr = args.cmd, args.project
        if args.group == "notes":
            if c == "list":
                return 0, api.notes_list(ctx, project=pr, page=args.page)
            if c == "add":
                return 0, api.notes_add(ctx, project=pr, page=args.page, anchor=_anchor(args.anchor_json),
                                        body=_body(args.body, args.body_file) or "", actor=args.actor)
            if c == "promote":
                return 0, api.notes_promote(ctx, project=pr, n=args.id, issue_type=args.issue_type,
                                            title=args.title, labels=args.label, actor=args.actor)
            return 0, api.notes_edit(ctx, project=pr, n=args.id, actor=args.actor)
        if c == "labels":
            if args.provision:
                return 0, api.provision_labels(ctx, project=pr, dry_run=args.dry_run)
            return 0, api.labels(ctx, project=pr)
        if c == "list":
            return 0, api.list_issues(ctx, project=pr, workspace=args.workspace, state=args.state,
                                      label=args.label, issue_type=args.issue_type,
                                      spec_ref=args.spec_ref, text=args.text,
                                      anchor_page=args.anchor_page, priority=args.priority,
                                      sync_state=args.sync_state, limit=args.limit)
        if c == "show":
            return 0, api.show(ctx, project=pr, n=args.id, full=args.full)
        if c == "comments":
            return 0, api.comments(ctx, project=pr, n=args.id)
        if c == "forge":
            from .issues import migrate as mig
            if args.create:
                return 0, mig.create_repo(ctx, project=pr, backend=args.create, owner=args.owner, name=args.name,
                                          private=args.private, host=args.host, description=args.description,
                                          api_base=args.api_base, actor=args.actor)
            return 0, mig.forge_status(ctx, project=pr, decline=args.decline)
        if c == "migrate":
            from .issues import migrate as mig
            return 0, mig.migrate(ctx, project=pr, to=args.to, owner=args.owner, repo=args.repo,
                                  api_base=args.api_base, apply=args.apply, actor=args.actor)
        if c == "create":
            return 0, api.create(ctx, project=pr, title=args.title, issue_type=args.issue_type,
                                 body=_body(args.body, args.body_file) or "", labels=args.label,
                                 spec_refs=args.spec_ref, spec_version=args.spec_version,
                                 links=_links(args.link), anchor=_anchor(args.anchor_json),
                                 priority=args.priority, depends_on=args.depends_on,
                                 milestone=args.milestone, actor=args.actor)
        if c == "comment":
            return 0, api.comment(ctx, project=pr, n=args.id, body=_body(args.body, args.body_file) or "",
                                  actor=args.actor)
        if c == "label":
            return 0, api.label(ctx, project=pr, n=args.id, set_label=args.set_label, add=args.add,
                                remove=args.remove, actor=args.actor, run=args.run)
        if c == "edit":
            return 0, api.edit(ctx, project=pr, n=args.id, title=args.title, assignees=args.assignee,
                               milestone=args.milestone, body=_body(args.body, args.body_file),
                               spec_refs=args.spec_ref, spec_version=args.spec_version,
                               priority=api.UNSET if args.priority is None else args.priority,
                               depends_on=None if args.depends_on is None
                               else [d for d in args.depends_on if d.strip()],
                               actor=args.actor, run=args.run)
        if c == "edit-comment":
            return 0, api.edit_comment(ctx, project=pr, n=args.id, c=args.comment,
                                       body=_body(args.body, args.body_file) or "", actor=args.actor)
        if c == "close":
            return 0, api.close(ctx, project=pr, n=args.id, reason=args.reason, actor=args.actor, run=args.run)
        if c == "reopen":
            return 0, api.reopen(ctx, project=pr, n=args.id, actor=args.actor, run=args.run)
        if c == "queue":
            if args.check:
                if args.state:
                    raise UsageError("--check reports issues, not queue entries: it takes no --state")
                return 0, api.queue_check(ctx, project=pr, indicator=args.indicator)
            if args.indicator:
                raise UsageError("--indicator filters the --check report: pass --check")
            return 0, api.queue(ctx, project=pr, state=args.state)
        if c == "enqueue":
            # $SPECITOUT_RUN is the default for --run; a plan has no run, so it is not used.
            return 0, api.enqueue(ctx, project=pr, ids=args.id, action=args.action, actor=args.actor,
                                  run=None if args.plan else args.run, plan=args.plan)
        if c == "dispatch":
            return 0, api.dispatch(ctx, project=pr, ids=args.id or None, actor=args.actor,
                                   runs=(args.run or "").split(",") if args.run else None)
        if c == "start":
            return 0, api.queue_start(ctx, project=pr, n=args.id, run=args.run, actor=args.actor)
        if c == "finish":
            return 0, api.queue_finish(ctx, project=pr, n=args.id, run=args.run,
                                       result=args.result, actor=args.actor, outcome=args.outcome)
        if c == "cancel":
            if (args.id is None) == (args.run is None):
                raise UsageError("cancel takes either an issue id or --run, not both and not neither")
            return 0, api.cancel(ctx, project=pr, n=args.id, run=args.run, reason=args.reason,
                                 actor=args.actor)
        if c == "resume":
            return 0, api.resume(ctx, project=pr)
        if args.status:
            return 0, api.sync_status(ctx, project=pr, workspace=args.workspace)
        return 0, api.sync(ctx, project=pr, workspace=args.workspace, reindex_only=args.reindex,
                           pull_only=args.pull_only)
    finally:
        ctx.close()


def main(argv: list[str] | None = None) -> int:
    try:
        code, out = run(sys.argv[1:] if argv is None else argv)
    except UsageError as err:
        code, out = 2, {"error": f"usage: {err}"}
    except IssueError as err:
        # Structured detail an error may carry, e.g. an unsupported backend (R-ISSUE-022).
        code, out = 1, {"error": str(err), **(getattr(err, "details", None) or {})}
    except Exception as err:   # never leave stdout empty on an unexpected failure
        code, out = 1, {"error": f"{type(err).__name__}: {err}"}
    _emit(out)
    return code


if __name__ == "__main__":
    sys.exit(main())
