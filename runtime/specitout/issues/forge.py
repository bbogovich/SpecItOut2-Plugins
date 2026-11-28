"""GitHub and Gitea backends over REST (standard library `urllib` only).

UNVERIFIED AGAINST REAL SERVERS: request and response shapes are exercised against a
stub server in the test suite; no call here has been made to github.com or a live Gitea.

Forges have no native place for SpecItOut's `type`, `spec-refs`, `spec-version`,
`links`, `state-reason` (Gitea) or the acting actor. The fields set once at creation —
`type`, the creating actor, `anchor` — travel in a trailing HTML comment in the body,
invisible when rendered and never rewritten after creation:

    <!-- specitout: {"type": "bug", "actor": "agent:claude"} -->

The fields that change (priority, dependencies, spec references, spec version, links,
state reason) travel in metadata comments instead (R-ISSUE-024; see `sync.py`). Older
issues carry them in the body block too; that is read as their value until a metadata
comment overrides it.

Tokens are read from the environment variable NAMED in .specitout/sdd.json, then the global
config, then the forge's own CLI (`gh auth token`, `gt auth token`: the account git and the CLI
already use); the token itself is never stored in the project.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

from .model import IssueError

META_RE = re.compile(r"\n*<!-- specitout: (\{.*?\}) -->\s*$", re.S)
TIMEOUT = 30


def embed_meta(body: str, meta: dict) -> str:
    meta = {k: v for k, v in meta.items() if v not in (None, [], "")}
    body = strip_meta(body)[0].rstrip("\n")
    if not meta:
        return body
    return f"{body}\n\n<!-- specitout: {json.dumps(meta, ensure_ascii=False)} -->"


def strip_meta(body: str | None) -> tuple[str, dict]:
    body = body or ""
    m = META_RE.search(body)
    if not m:
        return body, {}
    try:
        meta = json.loads(m.group(1))
    except json.JSONDecodeError:
        return body, {}
    return body[:m.start()].rstrip("\n"), meta if isinstance(meta, dict) else {}


def _config_token(kind: str) -> str | None:
    """The backend's token from the global config, if one is stored there.

    Imported lazily and failure-tolerantly: a missing or malformed config must produce
    "no token", the message that names the fix, rather than an import-time crash in
    something as central as the forge client.
    """
    try:
        from ..config import load_config
        return ((load_config({}) or {}).get("tokens") or {}).get(kind) or None
    except Exception:
        return None


def _ts(v: str | None) -> str | None:
    if not v:
        return None
    return re.sub(r"\.\d+(?=Z|[+-])", "", v).replace("+00:00", "Z")


class ForgeClient:
    kind = ""

    def __init__(self, sdd: dict):
        self.owner = sdd["owner"]
        self.repo = sdd["repo"]
        section = sdd.get(self.kind) or {}
        self.api_base = (section.get("apiBase") or self.default_base()).rstrip("/")
        token_env = section.get("tokenEnv") or self.default_token_env()
        # The environment wins, so a one-off run or CI can override without editing
        # anything; otherwise the token comes from ~/.claude/specitout.json, which is what
        # lets the app and the skills reach a forge without every caller exporting a
        # variable. A token is never read from sdd.json: that file is committed.
        self.token = os.environ.get(token_env) or _config_token(self.kind)
        self.token_env = token_env

    def default_base(self) -> str:
        raise NotImplementedError

    def default_token_env(self) -> str:
        raise NotImplementedError

    def auth_header(self) -> dict:
        raise NotImplementedError

    def cli_token_command(self) -> list[str] | None:
        """The forge CLI command that prints the signed-in account's token for this host."""
        return None

    def cli_token(self) -> str | None:
        """The token of the account the forge's CLI is signed in to, asked for only when nothing else gave one.
        SPECITOUT_NO_CLI_TOKEN=1 turns it off (tests, or a deliberate token-only setup)."""
        if os.environ.get("SPECITOUT_NO_CLI_TOKEN"):
            return None
        cmd = self.cli_token_command()
        if not cmd or not shutil.which(cmd[0]):
            return None
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return None
        tok = r.stdout.strip()
        return tok if r.returncode == 0 and tok and "\n" not in tok else None

    # ── transport ──────────────────────────────────────────────────────────
    def request(self, method: str, path: str, payload=None, query: dict | None = None):
        if not self.token:
            self.token = self.cli_token()
        if not self.token:
            cli = (self.cli_token_command() or ["the forge CLI"])[0]
            raise IssueError(
                f"{self.kind}: no API token. Sign in with `{cli} auth login`, set {self.token_env}, or store it once with "
                f"`sio config --set-token {self.kind}=<token>` (written to "
                "~/.claude/specitout.json, mode 0600 — never to the project's sdd.json, "
                "which is committed).")
        url = f"{self.api_base}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Accept": "application/json", "Content-Type": "application/json",
            "User-Agent": "specitout-sio", **self.auth_header()})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                raw = resp.read()
                link = resp.headers.get("Link", "")
                return (json.loads(raw) if raw else None), link
        except urllib.error.HTTPError as err:
            try:
                detail = err.read().decode(errors="replace")[:300]
            finally:
                err.close()
            raise IssueError(f"{self.kind} {method} {path} -> HTTP {err.code}: {detail}") from err
        except urllib.error.URLError as err:
            raise IssueError(f"{self.kind} {method} {path} failed: {err.reason}") from err

    def repo_path(self, suffix: str = "") -> str:
        return f"/repos/{urllib.parse.quote(self.owner)}/{urllib.parse.quote(self.repo)}{suffix}"

    # ── normalisation to the local issue format's field names ──────────────
    def normalise_issue(self, raw: dict) -> dict:
        body, meta = strip_meta(raw.get("body"))
        user = (raw.get("user") or {}).get("login", "unknown")
        actor = meta.get("actor") or f"human:{user}"
        closed_by = (raw.get("closed_by") or {}).get("login")
        return {
            "id": raw["number"], "title": raw.get("title") or "",
            "type": meta.get("type"),
            "state": raw.get("state"), "state-reason": raw.get("state_reason") or meta.get("state-reason"),
            "labels": [lab["name"] for lab in raw.get("labels") or []],
            "assignees": [a["login"] for a in raw.get("assignees") or []],
            "milestone": (raw.get("milestone") or {}).get("title"),
            "locked": bool(raw.get("locked") or raw.get("is_locked")),
            "spec-version": meta.get("spec-version"), "spec-refs": meta.get("spec-refs") or [],
            "links": meta.get("links") or [],
            # A forge has no field for these, so they travel in the metadata block — the
            # same place spec refs do. Without them a forge-backed project loses issue
            # grouping, batch actions and the queue analyst.
            "priority": meta.get("priority"), "depends-on": meta.get("depends-on") or [],
            "created": _ts(raw.get("created_at")), "created-by": actor,
            "modified": _ts(raw.get("updated_at")), "modified-by": [actor],
            "closed": _ts(raw.get("closed_at")),
            "closed-by": f"human:{closed_by}" if closed_by else None,
            "forge": self.kind, "forge-number": raw["number"], "forge-url": raw.get("html_url"),
            "_body": body,
            # The hidden block as found, so a body pushed by sync keeps it byte-for-byte.
            "_meta": meta,
            "_comments": int(raw.get("comments") or 0),
            # Only anchored issues carry the key, so unanchored history files are unchanged.
            **({"anchor": meta["anchor"]} if isinstance(meta.get("anchor"), dict) else {}),
        }

    def normalise_comment(self, raw: dict) -> dict:
        body, meta = strip_meta(raw.get("body"))
        actor = meta.get("actor") or f"human:{(raw.get('user') or {}).get('login', 'unknown')}"
        return {"forge-id": str(raw["id"]), "created": _ts(raw.get("created_at")), "created-by": actor,
                "modified": _ts(raw.get("updated_at")), "modified-by": [actor], "_body": body}

    # ── operations ─────────────────────────────────────────────────────────
    def list_issues(self) -> list[dict]:
        raise NotImplementedError

    def list_comments(self, number: int) -> list[dict]:
        raise NotImplementedError

    def create_issue(self, title: str, body: str, labels: list[str], meta: dict) -> int:
        raise NotImplementedError

    def add_comment(self, number: int, body: str, actor: str) -> str | None:
        """Returns the forge's id for the new comment, which is what lets a migration
        stamp it onto the local comment it came from — without that, the next sync sees
        an unmatched forge comment and writes a second copy of it into the branch."""
        data, _ = self.request("POST", self.repo_path(f"/issues/{number}/comments"),
                               {"body": embed_meta(body, {"actor": actor})})
        return str(data["id"]) if isinstance(data, dict) and data.get("id") is not None else None

    def set_labels(self, number: int, labels: list[str]) -> None:
        raise NotImplementedError

    def create_label(self, name: str, color: str, description: str) -> None:
        """Create one label. Colours are six hex digits, no leading '#'."""
        raise IssueError(f"{self.kind}: creating labels is not implemented")

    def list_labels(self) -> list[dict]:
        """The forge's own label list, which is the topical vocabulary for a forge project
        (R-ISSUE-010)."""
        return [{"name": lab["name"], "description": lab.get("description") or ""}
                for lab in self._paged(self.repo_path("/labels"), {})]

    def edit(self, number: int, fields: dict) -> None:
        self.request("PATCH", self.repo_path(f"/issues/{number}"), fields)

    def get_issue(self, number: int) -> dict:
        data, _ = self.request("GET", self.repo_path(f"/issues/{number}"))
        return data

    def token_login(self) -> str | None:
        """The account this client's token writes as — the account agent writes come from,
        so `approved` applied by it on the forge is refused by sync (R-ISSUE-025)."""
        data, _ = self.request("GET", "/user")
        return data.get("login") if isinstance(data, dict) else None

    def label_actor(self, number: int, label: str) -> str | None:
        """The login that most recently added `label` to the issue, or None if unknown."""
        raise NotImplementedError


class GitHub(ForgeClient):
    kind = "github"

    def default_base(self):
        return "https://api.github.com"

    def default_token_env(self):
        return "GITHUB_TOKEN"

    def cli_token_command(self):
        u = urllib.parse.urlparse(self.api_base)
        host = "github.com" if u.hostname in ("api.github.com", None) else u.hostname
        return ["gh", "auth", "token", "--hostname", host]

    def auth_header(self):
        return {"Authorization": f"Bearer {self.token}", "X-GitHub-Api-Version": "2022-11-28"}

    def _paged(self, path: str, query: dict) -> list:
        out, page = [], 1
        while True:
            data, link = self.request("GET", path, query={**query, "per_page": 100, "page": page})
            out += data or []
            if 'rel="next"' not in link or not data:
                return out
            page += 1

    def numbers_taken(self):
        """Every number the repository has used, issues and pull requests alike (they share one
        sequence): [{number, title, pull_request}], in number order."""
        items = self._paged(self.repo_path("/issues"), {"state": "all"})
        return sorted(({"number": int(i["number"]), "title": i.get("title") or "",
                        "pull_request": bool(i.get("pull_request"))} for i in items), key=lambda x: x["number"])

    def list_issues(self):
        items = self._paged(self.repo_path("/issues"), {"state": "all"})
        # GitHub's issues endpoint also returns pull requests; they are not issues here.
        return [self.normalise_issue(i) for i in items if "pull_request" not in i]

    def list_comments(self, number):
        return [self.normalise_comment(c) for c in self._paged(self.repo_path(f"/issues/{number}/comments"), {})]

    def create_issue(self, title, body, labels, meta):
        data, _ = self.request("POST", self.repo_path("/issues"),
                               {"title": title, "body": embed_meta(body, meta), "labels": labels})
        return int(data["number"])

    def set_labels(self, number, labels):
        self.request("PUT", self.repo_path(f"/issues/{number}/labels"), {"labels": labels})

    def create_label(self, name, color, description):
        self.request("POST", self.repo_path("/labels"),
                     {"name": name, "color": color, "description": description})

    def label_actor(self, number, label):
        events = self._paged(self.repo_path(f"/issues/{number}/events"), {})
        for e in reversed(events):
            if e.get("event") == "labeled" and (e.get("label") or {}).get("name") == label:
                return (e.get("actor") or {}).get("login")
        return None


class Gitea(ForgeClient):
    kind = "gitea"

    def default_base(self):
        raise IssueError("gitea: .specitout/sdd.json must set gitea.apiBase (e.g. https://host/api/v1)")

    def default_token_env(self):
        return "GITEA_TOKEN"

    def cli_token_command(self):
        instance = re.sub(r"/api/v1/?$", "", self.api_base)
        return ["gt", "auth", "token", "--host", instance]

    def auth_header(self):
        return {"Authorization": f"token {self.token}"}

    def _paged(self, path: str, query: dict) -> list:
        out, page = [], 1
        while True:
            data, _ = self.request("GET", path, query={**query, "limit": 50, "page": page})
            if not data:
                return out
            out += data
            if len(data) < 50:
                return out
            page += 1

    def numbers_taken(self):
        items = self._paged(self.repo_path("/issues"), {"state": "all"})       # no type: both kinds
        return sorted(({"number": int(i["number"]), "title": i.get("title") or "",
                        "pull_request": bool(i.get("pull_request"))} for i in items), key=lambda x: x["number"])

    def list_issues(self):
        items = self._paged(self.repo_path("/issues"), {"state": "all", "type": "issues"})
        return [self.normalise_issue(i) for i in items if not i.get("pull_request")]

    def list_comments(self, number):
        return [self.normalise_comment(c) for c in self._paged(self.repo_path(f"/issues/{number}/comments"), {})]

    def _label_ids(self, names: list[str]) -> list[int]:
        """Gitea's label API takes ids, not names — resolve, and refuse unknown names."""
        known = {lab["name"]: lab["id"] for lab in self._paged(self.repo_path("/labels"), {})}
        missing = [n for n in names if n not in known]
        if missing:
            raise IssueError(f"gitea: labels not defined in {self.owner}/{self.repo}: {', '.join(missing)} "
                             "— create them in the repository first")
        return [known[n] for n in names]

    def create_issue(self, title, body, labels, meta):
        data, _ = self.request("POST", self.repo_path("/issues"),
                               {"title": title, "body": embed_meta(body, meta), "labels": self._label_ids(labels)})
        return int(data["number"])

    def set_labels(self, number, labels):
        self.request("PUT", self.repo_path(f"/issues/{number}/labels"), {"labels": self._label_ids(labels)})

    def create_label(self, name, color, description):
        # Gitea wants the colour with a leading '#'; GitHub refuses it. Same field,
        # different spelling, which is exactly the kind of thing that fails at runtime.
        self.request("POST", self.repo_path("/labels"),
                     {"name": name, "color": f"#{color.lstrip('#')}", "description": description})

    def label_actor(self, number, label):
        # Gitea records a label change as a timeline entry of type "label"; its body is "1"
        # when the label was added and empty when it was removed.
        timeline = self._paged(self.repo_path(f"/issues/{number}/timeline"), {})
        for e in reversed(timeline):
            if (e.get("type") == "label" and (e.get("label") or {}).get("name") == label
                    and str(e.get("body") or "") == "1"):
                return (e.get("user") or {}).get("login")
        return None


def client_for(project) -> ForgeClient:
    if project.backend == "github":
        return GitHub(project.sdd)
    if project.backend == "gitea":
        return Gitea(project.sdd)
    raise IssueError(f"project {project.name} has no forge backend")
