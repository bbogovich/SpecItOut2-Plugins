"""The project's forge choice, and moving a local issue store onto a forge.

    sio issues forge [--decline]            what sdd.json chose, and what the origin remote points at
    sio issues migrate [--to github|gitea] [--owner O --repo R] [--api-base URL] [--apply]
    sio issues forge --create github|gitea [--owner O] [--name N] [--private|--public] [--host URL]

A project with no origin remote (a new one, just initialized) lists `can_create`: the forge CLIs on
PATH (`gh` for GitHub, `gt` for Gitea) with a signed-in account. The developer picks the forge, the
owner, the name and the visibility; `forge --create` makes the repository with that CLI, adds it as
origin, pushes the current branch, and names the forge in sdd.json (through `migrate`).

A local project (`forge: none`) whose origin is on GitHub or a known Gitea host has an
undecided forge until the developer chooses: `migrate` onto it, or `forge --decline` (recorded
as `"forgeChoice": "declined"` in sdd.json, so nobody is asked again). Until then
`issues create` refuses and names both, so an agent asks rather than picks (never a silent
switch).

Migration keeps every issue's number. Issues and pull requests share one number sequence on a
forge, so local #n can become forge #n only when the forge has used no number yet — or only
numbers this migration itself used before it was interrupted (same titles, in order), which is
how a rerun resumes. Otherwise it refuses and says why; nothing is renumbered.

Each local issue, closed ones included, is created in id order with the body block `create`
writes (type, the creating actor, anchor). The issue file then records the forge, its number
and a baseline of what the forge holds — everything but the state it was opened in and the
metadata fields — so the sync that follows pushes the rest the ordinary way: metadata comments
(priority, depends-on, spec-refs, links), closing, assignees and every comment. Only after every
issue is recorded does sdd.json name the forge. The issues branch stays the record (R-ISSUE-006):
on Gitea, which may be reachable only on the LAN, push the branch as before.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import subprocess
import time
from urllib.parse import urlparse

from . import forge as forgemod
from . import model as m
from . import project as projmod
from . import sync as syncmod
from .store import issue_filename

PAUSE = {"github": 1.0, "gitea": 0.0}     # seconds between creations: GitHub's limit on content creation


class ForgeUndecided(m.IssueError):
    """`issues create` in a local project whose remote is on a forge nobody chose to use or decline."""

    def __init__(self, p, det: dict):
        super().__init__(
            f"{p.name}: the origin remote is on {det['backend']} ({det['owner']}/{det['repo']}), but "
            ".specitout/sdd.json has no forge choice. Ask the developer whether to keep issues on "
            f"{det['backend']}: `sio issues migrate --to {det['backend']} --apply` moves the local issues "
            "there with their numbers; `sio issues forge --decline` keeps them local and records that choice.")
        self.details = {"forge_undecided": True, "detected": det, "project_root": str(p.root)}


def undecided(ctx, p) -> dict | None:
    """The detected forge when the project's choice is still open, else None."""
    if p.backend != "none":
        return None
    dec = projmod.forge_decision(p.root, p.sdd, ctx.cfg)
    return dec["detected"] if not dec["chosen"] and dec["detected"] else None


def require_decided(ctx, p) -> None:
    det = undecided(ctx, p)
    if det:
        raise ForgeUndecided(p, det)


def _sdd_path(p):
    return p.root / ".specitout" / "sdd.json"


FORGE_KEYS = ("forge", "owner", "repo", "forgeChoice", "github", "gitea")


def _write_sdd(p, sdd: dict) -> None:
    """Write only the forge fields of `sdd` into the file as it is on disk. The project's
    in-memory sdd may be a caller's view (VibeItOut presents a prototype as an implementation),
    which must never reach the file."""
    disk = json.loads(_sdd_path(p).read_text())
    for k in FORGE_KEYS:
        if k in sdd:
            disk[k] = sdd[k]
        else:
            disk.pop(k, None)
    _sdd_path(p).write_text(json.dumps(disk, indent=2) + "\n")


def _cli_json(cmd: list[str]):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        return json.loads(r.stdout) if r.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return None


def forge_clis() -> list[dict]:
    """The accounts a forge CLI on PATH is signed in to: where a new repository can be created.
    `gh` (GitHub) and `gt` (Gitea); an older CLI without JSON status lists nothing."""
    out = []
    if shutil.which("gh"):
        for host, accts in ((_cli_json(["gh", "auth", "status", "--json", "hosts"]) or {}).get("hosts") or {}).items():
            for a in accts or []:
                if a.get("state") == "success" and a.get("login"):
                    out.append({"backend": "github", "cli": "gh", "host": host, "user": a["login"],
                                "active": bool(a.get("active"))})
    if shutil.which("gt"):
        got = _cli_json(["gt", "auth", "status", "--json", "active,credential_available,host,user"])
        for a in got if isinstance(got, list) else []:
            if a.get("credential_available") and a.get("user") and a.get("host"):
                url = a["host"].rstrip("/")
                url = url if "://" in url else f"https://{url}"
                out.append({"backend": "gitea", "cli": "gt", "host": urlparse(url).netloc, "url": url,
                            "user": a["user"], "active": bool(a.get("active")), "apiBase": f"{url}/api/v1"})
    return out


def _has_origin(p) -> bool:
    return bool(subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=p.root,
                               capture_output=True, text=True).stdout.strip())


def create_repo(ctx, *, project=None, backend: str, owner=None, name=None, private: bool = True,
                host=None, description=None, api_base=None, actor=None) -> dict:
    """Create the project's repository on a forge with its CLI, make it origin, push, and name the
    forge in sdd.json (any local issues move there with their numbers, through `migrate`)."""
    actor = m.require_actor(actor)
    p = ctx.project(project)
    if p.backend != "none":
        raise m.IssueError(f"{p.name} already keeps its issues on {p.backend} {p.owner}/{p.repo}")
    if _has_origin(p):
        raise m.IssueError(f"{p.name} already has an origin remote: `sio issues forge` shows where it points, "
                           "and `sio issues migrate` moves the issues there")
    accts = [a for a in forge_clis() if a["backend"] == backend
             and (not host or host in (a["host"], a.get("url")))]
    if not accts:
        cli = {"github": "gh", "gitea": "gt"}[backend]
        raise m.IssueError(f"no signed-in {cli} account{f' on {host}' if host else ''}: install {cli} and run "
                           f"`{cli} auth login`, or create the repository yourself and add it as origin")
    acct = next((a for a in accts if a["active"]), accts[0])
    owner, name = owner or acct["user"], name or p.root.name
    has_commit = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=p.root,
                                capture_output=True).returncode == 0
    vis = "--private" if private else "--public"
    if backend == "github":
        cmd = ["gh", "repo", "create", f"{owner}/{name}", vis, "--source", str(p.root), "--remote", "origin"]
    else:
        cmd = ["gt", "repo", "create", name if owner == acct["user"] else f"{owner}/{name}", vis,
               "--host", acct["url"], "--source", str(p.root), "--remote-name", "origin", "--no-input"]
    cmd += (["--push"] if has_commit else []) + (["--description", description] if description else [])
    r = subprocess.run(cmd, cwd=p.root, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    if r.returncode:
        raise m.IssueError(f"`{' '.join(cmd[:4])} …` failed: {(r.stderr or r.stdout).strip()[-400:]}")
    if not _has_origin(p):
        subprocess.run(["git", "remote", "add", "origin", _clone_url(backend, acct, owner, name)], cwd=p.root)
    out = {"created": f"{owner}/{name}", "backend": backend, "host": acct["host"], "private": private,
           "pushed": has_commit}
    try:
        out["forge"] = migrate(ctx, project=str(p.root), to=backend, owner=owner, repo=name, apply=True, actor=actor,
                               api_base=api_base or (acct.get("apiBase") if backend == "gitea" else None))
        out["next"] = out["forge"].get("next")
    except m.IssueError as err:                         # e.g. no API token yet: the repository exists, sdd.json waits
        out["forge"] = {"error": str(err)}
        out["next"] = (f"the repository exists, but sdd.json does not name it yet ({err}). Fix that, then "
                       f"`sio issues migrate --to {backend} --apply`")
    return out


def _clone_url(backend, acct, owner, name) -> str:
    base = "https://github.com" if backend == "github" else acct["url"]
    return f"{base}/{owner}/{name}.git"


def forge_status(ctx, *, project=None, decline: bool = False) -> dict:
    p = ctx.project(project)
    if decline:
        if p.backend != "none":
            raise m.IssueError(f"{p.name} already uses {p.backend}; declining applies to a local project")
        _write_sdd(p, {"forge": "none", "forgeChoice": "declined",
                       **{k: p.sdd[k] for k in ("owner", "repo", "github", "gitea") if k in p.sdd}})
        p = ctx.project(project)
    dec = projmod.forge_decision(p.root, p.sdd, ctx.cfg)
    out = {"project": p.name, **dec, "undecided": bool(dec["detected"] and not dec["chosen"])}
    if decline:
        out["declined"] = True
        out["next"] = "commit .specitout/sdd.json"
    elif out["undecided"]:
        d = dec["detected"]
        out["next"] = (f"ask the developer: `sio issues migrate --to {d['backend']} --apply` (issues move to "
                       f"{d['owner']}/{d['repo']} with their numbers) or `sio issues forge --decline` (stay local)")
    elif not dec["chosen"] and not dec["detected"] and not _has_origin(p):
        out["can_create"] = forge_clis()
        if out["can_create"]:
            out["next"] = ("ask the developer which forge and account to use, the repository name and visibility: "
                           "`sio issues forge --create github|gitea [--owner O] [--name N] [--private|--public] "
                           "[--host URL]`; or `sio issues forge --decline` (stay local)")
    return out


def _target(ctx, p, to, owner, repo, api_base) -> tuple:
    det = projmod.detect_forge(p.root, ctx.cfg)
    to = to or (det or {}).get("backend")
    if to not in ("github", "gitea"):
        raise m.IssueError("name the forge: --to github|gitea (the origin remote names no known forge)")
    same = det if det and det["backend"] == to else {}
    owner, repo = owner or same.get("owner"), repo or same.get("repo")
    if not (owner and repo):
        raise m.IssueError(f"--owner and --repo are needed: the origin remote names no {to} repository")
    sdd = {k: v for k, v in p.sdd.items() if k != "forgeChoice"}
    sdd.update(forge=to, owner=owner, repo=repo)
    if to == "gitea":
        base = api_base or ((sdd.get("gitea") or {}).get("apiBase")) or same.get("apiBase")
        if not base:
            raise m.IssueError("gitea needs --api-base (e.g. http://gitea.lan:3000/api/v1), or the host in "
                               "`forges.gitea` of ~/.claude/specitout.json")
        sdd["gitea"] = {**(sdd.get("gitea") or {}), "apiBase": base}
    elif api_base:
        sdd["github"] = {**(sdd.get("github") or {}), "apiBase": api_base}
    return dataclasses.replace(p, backend=to, sdd=sdd), sdd


def _resume_point(taken: list[dict], titles: dict) -> tuple[int, str | None]:
    """How many numbers this migration already used (1..k, in order, with the local titles),
    or a refusal saying why the numbers cannot match."""
    for i, t in enumerate(taken, start=1):
        what = "pull request" if t["pull_request"] else "issue"
        if t["number"] != i or t["pull_request"] or titles.get(i) != t["title"]:
            return 0, (f"the repository already has {len(taken)} issue(s) or pull request(s) (#{t['number']} is "
                       f"a {what} \"{t['title']}\" that this migration did not create). Forge numbers are "
                       "shared by issues and pull requests and only ever increase, so local #1 can no longer "
                       "become forge #1. Migrate into a repository with no issues or pull requests (a new "
                       "one, or this one after the developer deletes what is there); nothing was changed")
    return len(taken), None


def migrate(ctx, *, project=None, to=None, owner=None, repo=None, api_base=None, apply: bool = False,
            actor=None, pause: float | None = None) -> dict:
    from . import api                                   # the label provisioning and the sync it runs

    actor = m.require_actor(actor) if apply else actor
    p = ctx.project(project)
    if p.backend != "none":
        raise m.IssueError(f"{p.name} already keeps its issues on {p.backend} {p.owner}/{p.repo}")
    tp, sdd = _target(ctx, p, to, owner, repo, api_base)
    store = ctx.store(p)
    ids = store.issue_ids()
    if ids != list(range(1, len(ids) + 1)):
        gaps = sorted(set(range(1, (ids[-1] if ids else 0) + 1)) - set(ids))
        raise m.IssueError(f"local issue numbers have gaps ({', '.join(map(str, gaps[:10]))}"
                           f"{' …' if len(gaps) > 10 else ''}): a forge numbers without gaps, so the numbers "
                           "could not match; nothing was changed")
    docs = {n: store.read_issue(n) for n in ids}
    client = forgemod.client_for(tp)
    taken = client.numbers_taken()
    done, refusal = _resume_point(taken, {n: d.values.get("title") for n, d in docs.items()})
    if refusal:
        raise m.IssueError(f"cannot migrate {p.name} onto {tp.backend} {tp.owner}/{tp.repo}: {refusal}")
    if done > len(ids):
        raise m.IssueError(f"{tp.owner}/{tp.repo} has more issues than {p.name}; nothing was changed")
    plan = {"project": p.name, "to": tp.backend, "repo": f"{tp.owner}/{tp.repo}", "issues": len(ids),
            "open": sum(1 for d in docs.values() if d.values.get("state") == "open"),
            "already_created": done, "to_create": len(ids) - done,
            "labels": api._provision(tp, client, dry_run=True)["created"]}
    if not apply:
        return {"dry_run": True, **plan, "next": "rerun with --apply (it creates the issues on the forge)"}

    api._provision(tp, client, dry_run=False)
    pause = PAUSE.get(tp.backend, 0.0) if pause is None else pause
    names: list[str] = []
    try:
        with store.locked():
            for n in ids:
                doc = docs[n]
                v = doc.values
                if n > done:
                    meta = {"type": v.get("type"), "actor": v.get("created-by"),
                            **({"anchor": v["anchor"]} if v.get("anchor") else {})}
                    got = client.create_issue(v.get("title") or f"Issue {n}", doc.body or "",
                                              [str(x) for x in v.get("labels") or []], meta)
                    if got != n:
                        raise m.IssueError(f"{tp.backend} gave local #{n} the number #{got} (something else "
                                           "was created on the forge meanwhile); stopped")
                    if pause:
                        time.sleep(pause)
                # What the forge holds now: the issue as created, open, without the metadata fields.
                base = syncmod.baseline_of(syncmod.local_values(doc))
                base.update({"state": "open", "assignees": syncmod.norm("assignees", None),
                             **{f: syncmod.norm(f, None) for f in syncmod.META_FIELDS}})
                v.update({"forge": tp.backend, "forge-number": n, "baseline": base})
                syncmod.mark_written(store, n, doc, ())
                store._atomic_write(store.dir / issue_filename(n),
                                    syncmod.fmx.render(m.ISSUE_KEY_ORDER, doc.values, doc.raw, doc.body))
                names.append(issue_filename(n))
    finally:
        if names:
            with store.locked():
                syncmod._commit(store, names, f"Migrate {len(names)} issue(s) onto {tp.backend} "
                                              f"{tp.owner}/{tp.repo}\n\nActor: {actor}")
    _write_sdd(p, sdd)                                  # only now does the project name the forge
    result = {"migrated": True, **plan, "sdd": str(_sdd_path(p))}
    try:
        result["sync"] = api.sync(ctx, project=str(p.root))["synced"][0]
    except m.IssueError as err:                         # the branch holds it all; the next sync pushes the rest
        result["sync"] = {"error": str(err)}
    pend = result["sync"].get("pending") or 0 if isinstance(result["sync"], dict) else 0
    result["next"] = ("commit .specitout/sdd.json" + (f"; {pend} write(s) still pending: run `sio issues sync` "
                                                      "again (a forge rate limit leaves them for the next run)"
                                                      if pend or result["sync"].get("error") else ""))
    return result
