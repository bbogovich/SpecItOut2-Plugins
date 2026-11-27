"""Resolve a project: its root, backend, worktree location and workspace membership.

`.specitout/sdd.json` is the sole marker that a project is set up for SpecItOut
(R-ISSUE-001, R-WS-004): absent means *not configured*, never "forge-less".

Workspace definitions are owned by the app, in ~/.claude/specitout-workspaces.json
(see app Core/Workspace.swift, WorkspaceStore). This module only reads that file.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import gitops
from .model import KINDS, LIFECYCLE, IssueError

WORKSPACES_PATH = Path.home() / ".claude" / "specitout-workspaces.json"
BACKENDS = ("none", "github", "gitea")
# Forges the specification names but this client does not implement. A project declaring
# one is reported as having an *unsupported* backend — never as forge-less (`none`) or as
# unconfigured: either reading would split its issue record in two (R-ISSUE-022).
UNSUPPORTED_BACKENDS = ("gitlab",)


class UnsupportedBackend(IssueError):
    """A project declares a forge this client does not support. `details` is merged into
    the CLI's error document, so a caller can tell this apart from a misconfiguration."""

    def __init__(self, message: str, *, backend: str, root: Path):
        super().__init__(message)
        self.details = {"backend": backend, "backend_status": "unsupported", "project_root": str(root)}


@dataclass
class Project:
    root: Path
    key: str                       # normalised absolute path — the project's identity
    name: str
    backend: str                   # none | github | gitea
    sdd: dict
    worktree: Path
    workspaces: list[dict] = field(default_factory=list)   # [{id, name, role}]

    @property
    def owner(self) -> str:
        return "local" if self.backend == "none" else self.sdd.get("owner", "")

    @property
    def repo(self) -> str:
        return self.name if self.backend == "none" else self.sdd.get("repo", "")

    @property
    def kinds(self) -> tuple:
        """The tiers this repository holds: `kind` is one of definition, design, specification,
        implementation, or a list of them (R-ISSUE-009). Never guessed."""
        kind = self.sdd.get("kind")
        if isinstance(kind, list) and kind:
            out = tuple({"spec": "specification"}.get(k, k) for k in kind)
            bad = [k for k in out if k not in KINDS]
            if not bad:
                return out
            kind = bad[0]
        else:
            kind = {"spec": "specification"}.get(kind, kind)
        if kind in KINDS:
            return (kind,)
        self._refuse(kind)

    def kind_for(self, issue_type: str | None) -> str:
        """The tier an issue of this type belongs to here."""
        from .model import issue_kind
        return issue_kind(self.kinds, issue_type or "")

    @property
    def kind(self) -> str:
        """The kind for messages: one tier's name, or `a + b` for a repository holding several."""
        from .model import kinds_name
        return kinds_name(self.kinds)

    def _refuse(self, kind):
        if kind == "prototype":
            raise IssueError(f"project {self.name} is a VibeItOut prototype ({self.root}/.specitout/sdd.json has "
                             f"kind 'prototype'); this is SpecItOut's issue client — use VibeItOut's vio "
                             f"(VibeItOut/bin/vio, or rerun SpecItOut's scripts/check_setup.sh --repair so the "
                             f"~/.local/bin entries route by project kind) (R-ISSUE-009)")
        found = "has no 'kind'" if kind is None else f"has kind {kind!r}"
        raise IssueError(f"project {self.name} is misconfigured: {self.root}/.specitout/sdd.json {found}; "
                         f"it must declare \"kind\": one of {', '.join(KINDS)}, or a list of them (R-ISSUE-009)")

    def declared_labels(self) -> list[dict]:
        """The topical labels a local project declares: sdd.json `labels: [{name, description}]`
        (R-ISSUE-010). Lifecycle names are not topical, so they are never offered here."""
        raw = self.sdd.get("labels")
        if raw is None:
            return []
        if not isinstance(raw, list) or not all(isinstance(x, dict) and isinstance(x.get("name"), str)
                                                and x["name"].strip() for x in raw):
            raise IssueError(f"project {self.name} is misconfigured: sdd.json 'labels' must be a list of "
                             "{\"name\": ..., \"description\": ...} objects (R-ISSUE-010)")
        return [{"name": x["name"], "description": x.get("description") or ""}
                for x in raw if x["name"] not in LIFECYCLE]

    @property
    def spec_path(self) -> Path:
        rel = self.sdd.get("spec") or "../SpecItOut-Specification/docs"
        return (self.root / rel).resolve()


def normalise(path: str | Path) -> str:
    """Canonical project identity: symlinks resolved.

    realpath, not abspath: the same project is routinely reached by more than one path
    — macOS maps /var to /private/var, and SpecItOut itself is also reached through the
    ~/.claude/specitout-repo alias. Without resolving, one project reads as two, and a
    workspace member never matches the repository it names.
    """
    p = os.path.realpath(os.path.expanduser(str(path)))
    return p.rstrip("/") or "/"


def worktree_path(worktrees_dir: str, key: str, name: str) -> Path:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") or "project"
    digest = hashlib.sha1(key.encode()).hexdigest()[:10]
    return Path(worktrees_dir) / f"{slug}-{digest}"


def load_workspaces(path: Path = WORKSPACES_PATH) -> list[dict]:
    """The app's workspace store; missing or unreadable means no workspaces (not an error)."""
    try:
        doc = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        return []
    return doc.get("workspaces", []) if isinstance(doc, dict) else []


def memberships(key: str, workspaces: list[dict]) -> list[dict]:
    out = []
    for ws in workspaces:
        roles = []
        spec = (ws.get("specification") or {}).get("path")
        if spec and normalise(spec) == key:
            roles.append("specification")
        for impl in ws.get("implementations") or []:
            if impl.get("path") and normalise(impl["path"]) == key:
                roles.append("implementation")
        for role in roles:
            out.append({"id": ws.get("id"), "name": ws.get("name"), "role": role})
    return out


# ── the forge a repository's remote points at ──────────────────────────────
# `forge` in sdd.json is the project's choice of issue backend. A repository whose origin is on
# GitHub or a known Gitea host, but whose sdd.json never chose (no `forge`, or `none` with no
# `forgeChoice`), has an undecided forge: the client says so rather than pick one, and the
# skills ask the developer (migrate onto it, or decline and stay local).
FORGE_CHOICES = ("declined",)          # sdd.json `forgeChoice`: "none" was chosen, ask no more
_REMOTE = re.compile(r"^(?:(?P<scheme>[a-z+]+)://)?(?:[^@/]+@)?(?P<host>[^:/]+)(?::(?P<port>\d+))?[:/]"
                     r"(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?/?$")


def gitea_hosts(cfg: dict) -> dict:
    """host → apiBase, from `forges.gitea` in the global config: a list of hosts, or of
    {"host": "gitea.lan", "apiBase": "http://gitea.lan:3000/api/v1"}."""
    out = {}
    for h in ((cfg.get("forges") or {}).get("gitea") or []):
        if isinstance(h, str):
            out[h.lower()] = None
        elif isinstance(h, dict) and h.get("host"):
            out[str(h["host"]).lower()] = h.get("apiBase")
    return out


def parse_remote(url: str, cfg: dict) -> dict | None:
    """The forge a remote URL names: {backend, owner, repo, host[, apiBase]}, or None."""
    m = _REMOTE.match((url or "").strip())
    if not m:
        return None
    host = m.group("host").lower()
    owner, repo = m.group("owner"), m.group("repo")
    if host in ("github.com", "www.github.com"):
        return {"backend": "github", "owner": owner, "repo": repo, "host": "github.com", "remote": url}
    gitea = gitea_hosts(cfg)
    if host in gitea:
        scheme = "https" if m.group("scheme") in (None, "ssh", "git+ssh") else m.group("scheme")
        base = gitea[host] or f"{scheme}://{host}/api/v1"
        return {"backend": "gitea", "owner": owner, "repo": repo, "host": host, "apiBase": base, "remote": url}
    return None


def detect_forge(root: Path, cfg: dict) -> dict | None:
    """The forge remote.origin.url points at (read from .git/config through git), or None."""
    url = gitops.git(root, "config", "--get", "remote.origin.url", check=False)
    return parse_remote(url, cfg) if url else None


def forge_decision(root: Path, sdd: dict, cfg: dict) -> dict:
    """{chosen, forge, detected}: whether the project's backend was chosen, and what the remote
    points at. Chosen means a forge is set, or `forgeChoice` records that none was chosen."""
    forge = sdd.get("forge") or "none"
    chosen = forge != "none" or sdd.get("forgeChoice") in FORGE_CHOICES
    return {"forge": forge, "chosen": chosen, "choice": sdd.get("forgeChoice"),
            "detected": detect_forge(root, cfg)}


def resolve(path: str | Path | None, cfg: dict, workspaces_path: Path | None = None) -> Project:
    start = Path(path or os.getcwd())
    if not start.exists():
        raise IssueError(f"project path does not exist: {start}")
    root = gitops.toplevel(start)
    sdd_file = root / ".specitout" / "sdd.json"
    if not sdd_file.exists():
        raise IssueError(f"{root} is not configured for SpecItOut: no .specitout/sdd.json "
                         "(the project has not been set up; see R-WS-004)")
    try:
        sdd = json.loads(sdd_file.read_text())
    except json.JSONDecodeError as err:
        raise IssueError(f"{sdd_file} is not valid JSON: {err}") from err
    backend = sdd.get("forge", "none") or "none"
    if backend in UNSUPPORTED_BACKENDS:
        raise UnsupportedBackend(
            f"{root}: the project's issue backend {backend!r} is unsupported — this client "
            f"supports {', '.join(BACKENDS)}. Its issues are not read or written here, and it is "
            "not treated as a project without a forge (R-ISSUE-022)", backend=backend, root=root)
    if backend not in BACKENDS:
        raise IssueError(f"{sdd_file}: unknown forge {backend!r}; expected one of {', '.join(BACKENDS)}")
    if backend != "none" and not (sdd.get("owner") and sdd.get("repo")):
        # A forge named without its repository: take owner and repo (and a Gitea apiBase) from
        # the origin remote when it points at that forge; never a different forge.
        det = detect_forge(root, cfg)
        if not det or det["backend"] != backend:
            raise IssueError(f"{sdd_file}: forge {backend!r} requires 'owner' and 'repo' (the origin remote "
                             "does not name a repository on that forge)")
        sdd = {**sdd, "owner": sdd.get("owner") or det["owner"], "repo": sdd.get("repo") or det["repo"]}
        if backend == "gitea" and not (sdd.get("gitea") or {}).get("apiBase"):
            sdd["gitea"] = {**(sdd.get("gitea") or {}), "apiBase": det["apiBase"]}
    key = normalise(root)
    name = sdd.get("project") or root.name
    ws = load_workspaces(workspaces_path or WORKSPACES_PATH)
    return Project(
        root=root, key=key, name=name, backend=backend, sdd=sdd,
        worktree=worktree_path(cfg["issues"]["worktrees"], key, name),
        workspaces=memberships(key, ws),
    )
