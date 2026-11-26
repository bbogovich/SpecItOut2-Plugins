"""Two-way sync between a project's `issues` branch and its forge (R-ISSUE-006, R-ISSUE-024..025).

The branch is authoritative. Each issue file keeps, under `baseline`, the values of the
synchronised fields that the branch and the forge last agreed on. A sync compares both
sides against it, field by field:

- changed on neither side — nothing to do;
- changed on one side — taken from that side (a forge change only once it passes the same
  rules as a client write; a local change is pushed);
- changed on both sides — a conflict: each side keeps its value, a comment with the diff is
  posted on both, and the issue is marked conflicted until an ordinary client write of the
  chosen value resolves it.

Fields the forge has no place for travel in **metadata comments** on the forge issue (the
newest one wins, key by key). They are folded into the issue's fields and never imported as
comments.

A sync runs in three phases so that no network call is made while the per-project write
lock is held (the app's writes wait at most a few seconds for it):

  0. fetch    — the forge's issues, and the comments of every issue that may have changed;
  A. merge    — under the lock: compare, take, mark conflicts, renumber unpushed comments,
                one commit; decide what to push;
  B. push     — no lock: field updates, metadata comments, unpushed comments;
  C. record   — under the lock: move the baseline to what was pushed, stamp forge ids on the
                pushed comments, one commit.

A crash between B and C loses nothing: the next sync finds both sides equal (a field) or
recognises its own comment by body and actor (a comment), and records the agreement.

UNVERIFIED AGAINST REAL SERVERS, like `forge.py`: exercised against a stub forge only.
"""

from __future__ import annotations

import contextlib
import difflib
import fcntl
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import forge as forgemod
from . import frontmatter as fmx
from . import gitops
from . import model as m
from . import workqueue as wq
from .store import Doc, LocalStore, comment_filename, issue_filename, read_doc

SYNC_ACTOR = "agent:sio"

# What two-way sync carries (R-ISSUE-024). Comments are reconciled separately.
SYNC_FIELDS = ("title", "body", "state", "state-reason", "labels", "assignees", "priority",
               "depends-on", "spec-refs", "spec-version", "links")
# Fields with no forge-native place: they travel in metadata comments.
META_FIELDS = ("priority", "depends-on", "spec-refs", "spec-version", "links", "state-reason")
PATCH_FIELDS = ("title", "body", "state", "assignees")
LIST_FIELDS = ("labels", "assignees", "depends-on", "spec-refs", "links")
# Order carries no meaning for these, and the two sides list them differently.
SET_FIELDS = ("labels", "assignees")
STATE_REASONS = (None, "completed", "not_planned", "reopened")

# Kept from the forge on every sync; the branch has no say in them.
MIRRORED = ("milestone", "locked", "forge", "forge-number", "forge-url")

MARKER = "**SpecItOut metadata**"
MARKER_LINE = (f"{MARKER} — written by sync, not discussion. To change these values, post a "
               "new comment in this same format with the JSON edited; the newest one wins.")
_META_BLOCK = re.compile(r"```(?:json)?\s*\n(.*?)\n```", re.S)

SYNC_LOCK_TIMEOUT = 120.0


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── values ──────────────────────────────────────────────────────────────────

def _text(v) -> str:
    return (v or "").replace("\r\n", "\n").strip()


def norm(f: str, v):
    """The comparable form of a field's value, which is also what `baseline` stores.

    The body is stored as a digest: the baseline only has to tell "changed" from "not", and
    the description already lives in the file, as the issue's own body."""
    if f == "body":
        return "sha256:" + hashlib.sha256(_text(v).encode()).hexdigest()
    if f in LIST_FIELDS:
        items = v if isinstance(v, list) else ([] if v in (None, "") else [v])
        if f == "links":
            out = [{"rel": str(x.get("rel")), "target": str(x.get("target"))}
                   for x in items if isinstance(x, dict)]
            return out
        out = [str(x) for x in items if x not in (None, "")]
        return sorted(out) if f in SET_FIELDS else out
    if v is None or isinstance(v, fmx._Unparsed):
        return None
    s = str(v).strip()
    return s or None


def stored(f: str, v):
    """A baseline value as read back from the file, in comparable form."""
    if f == "body":
        return v if isinstance(v, str) and v.startswith("sha256:") else norm(f, v)
    return norm(f, v)


def local_values(doc: Doc) -> dict:
    return {f: (doc.body if f == "body" else doc.values.get(f)) for f in SYNC_FIELDS}


def baseline_of(values: dict) -> dict:
    return {f: norm(f, values.get(f)) for f in SYNC_FIELDS}


def _ordered_labels(labels) -> list[str]:
    """Lifecycle label first, then the topical ones in the order given — the branch's layout."""
    labels = [str(x) for x in labels or []]
    return [x for x in labels if x in m.LIFECYCLE] + [x for x in labels if x not in m.LIFECYCLE]


def parse_metadata(body: str | None) -> dict | None:
    """The fields a metadata comment carries, or None if the comment is not one."""
    text = _text(body)
    if not text.startswith(MARKER):
        return None
    block = _META_BLOCK.search(text)
    if not block:
        return None
    try:
        data = json.loads(block.group(1))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    out = {}
    for k in META_FIELDS:
        if k not in data:
            continue
        v = data[k]
        if k in LIST_FIELDS and not isinstance(v, list):
            continue   # a malformed list is ignored, not taken as "cleared"
        out[k] = v
    return out


def render_metadata(values: dict) -> str:
    data = {k: values.get(k) for k in META_FIELDS}
    for k in LIST_FIELDS:
        if k in data and data[k] is None:
            data[k] = []
    return f"{MARKER_LINE}\n\n```json\n{json.dumps(data, ensure_ascii=False, indent=2)}\n```"


def split_comments(fcomments: list[dict]) -> tuple[list[dict], list[dict]]:
    """(metadata comments, discussion comments), each in the forge's order."""
    ordered = sorted(fcomments, key=comment_order)
    meta = [c for c in ordered if parse_metadata(c.get("_body")) is not None]
    return meta, [c for c in ordered if parse_metadata(c.get("_body")) is None]


def forge_values(fi: dict, meta_comments: list[dict]) -> dict:
    """The forge's value of every synchronised field. The metadata fields start from the
    body's hidden block (issues written before metadata comments existed) and each metadata
    comment, oldest first, overrides the keys it carries."""
    meta = {k: fi.get(k) for k in META_FIELDS}
    for c in meta_comments:
        meta.update(parse_metadata(c.get("_body")) or {})
    return {"title": fi.get("title") or "", "body": fi.get("_body") or "", "state": fi.get("state"),
            "labels": _ordered_labels(fi.get("labels")), "assignees": list(fi.get("assignees") or []),
            **meta}


def comment_order(comment: dict):
    """Created time, then id AS A NUMBER: "100" must sort after "99" (SpecItOut#56)."""
    fid = str(comment.get("forge-id") or "")
    return (comment.get("created") or "", int(fid) if fid.isdigit() else 0, fid)


def _apply(doc: Doc, f: str, v) -> None:
    if f == "body":
        doc.body = v or ""
    elif f == "labels":
        doc.values[f] = _ordered_labels(v)
    elif f in LIST_FIELDS:
        doc.values[f] = list(v or [])
    else:
        doc.values[f] = v


# ── comments posted by sync ─────────────────────────────────────────────────

def _lines(f: str, v) -> list[str]:
    if f == "body":
        return _text(v).split("\n") if _text(v) else []
    if f in LIST_FIELDS:
        items = norm(f, v)
        return [json.dumps(x, ensure_ascii=False) if isinstance(x, dict) else str(x) for x in items]
    v = norm(f, v)
    return [] if v is None else [v]


def conflict_comment(f: str, local, remote, backend: str) -> str:
    diff = "\n".join(difflib.unified_diff(_lines(f, local), _lines(f, remote),
                                          fromfile="local (issues branch)", tofile=f"remote ({backend})",
                                          lineterm=""))
    return (f"**Sync conflict on `{f}`.** It changed both on the issues branch and on {backend} since "
            f"they last agreed. Sync has not chosen a winner: the branch keeps its value and {backend} "
            "keeps its own (R-ISSUE-025). Resolve it with an ordinary write of the value you want — "
            "`sio issues edit`, `sio issues label`, or the app — and the next sync pushes it and clears "
            f"the conflict.\n\n```diff\n{diff}\n```")


def refusal_comment(f: str, reason: str, backend: str) -> str:
    return (f"**Sync refused a change made on {backend} to `{f}`.** {reason}\n\nA change made on the "
            "forge passes the same rules as a client write before it is taken. This one did not, so it "
            f"was not imported, and {backend} has been restored to the branch's value (R-ISSUE-025).")


# ── the gates (R-ISSUE-025: a forge change passes the client's rules) ────────

class Gatekeeper:
    """Who applied a gated label on the forge. Only asked for a human-only or after-approval
    label, so routine syncs make no extra request."""

    def __init__(self, client, project):
        self.client = client
        section = (project.sdd.get(project.backend) or {}) if project.backend != "none" else {}
        self.agent_accounts = {str(a) for a in section.get("agentAccounts") or []}
        self._login = None
        self._asked = False

    def actor_for(self, n: int, label: str) -> str | None:
        try:
            who = self.client.label_actor(n, label)
        except (m.IssueError, NotImplementedError):
            return None
        if not who:
            return None
        if not self._asked:
            self._asked = True
            try:
                self._login = self.client.token_login()
            except m.IssueError:
                self._login = None
        agent = who in self.agent_accounts or (self._login is not None and who == self._login)
        safe = re.sub(r"[^A-Za-z0-9._-]", "-", str(who)) or "unknown"
        return f"{'agent' if agent else 'human'}:{safe}"


def gate(p, n: int, issue_type: str | None, before: dict, after: dict, changed: set,
         n_comments: int, keeper: Gatekeeper | None) -> dict[str, str]:
    """Field -> why the forge's change to it is refused. Empty when everything passes."""
    out: dict[str, str] = {}
    t = issue_type or ""

    def refuse(f, why):
        out.setdefault(f, why)

    if "title" in changed:
        title = after.get("title") or ""
        if not title.strip() or "\n" in title:
            refuse("title", "A title must be a single, non-empty line.")
    if "labels" in changed:
        labels = list(after.get("labels") or [])
        lifecycle = [x for x in labels if x in m.LIFECYCLE]
        if len(lifecycle) > 1:
            refuse("labels", f"It sets {len(lifecycle)} lifecycle labels ({', '.join(lifecycle)}); an "
                             "issue carries exactly one (R-ISSUE-009).")
        elif not lifecycle and after.get("state") == "open":
            refuse("labels", "It leaves the open issue with no lifecycle label; an open issue carries "
                             "exactly one (R-ISSUE-009).")
        elif lifecycle and lifecycle[0] != m.lifecycle_of(before.get("labels")):
            new, cur = lifecycle[0], m.lifecycle_of(before.get("labels"))
            try:
                m.validate_lifecycle_for_kind(new, p.kinds)
                m.validate_lifecycle_for_type(new, t, p.kind_for(t) == "implementation")
                actor = "human:forge"
                if new in m.HUMAN_ONLY or new in m.AFTER_APPROVED:
                    actor = keeper.actor_for(n, new) if keeper else None
                    if actor is None:
                        raise m.IssueError(
                            f"Sync could not confirm which forge account applied {new!r}, and only a "
                            "person may set it. Set it with `sio issues label --set` as a human, or in "
                            "the app.")
                m.check_lifecycle_transition(cur, new, actor, p.kind_for(t), after.get("links"))
                if t == "bug" and new in m.BUG_POST_DIAGNOSIS:
                    if not after.get("spec-refs"):
                        raise m.IssueError(f"A bug cannot move to {new!r} without spec references "
                                           "(R-ISSUE-008).")
                    if n_comments < 1:
                        raise m.IssueError(f"A bug cannot move to {new!r} without an analysis comment "
                                           "(R-ISSUE-008).")
            except m.IssueError as err:
                refuse("labels", str(err))
        try:
            declared = [d["name"] for d in p.declared_labels()]
        except m.IssueError:
            declared = []
        if declared and "labels" not in out:
            added = [x for x in m.topical(labels) if x not in (before.get("labels") or [])]
            bad = [x for x in added if x not in declared]
            if bad:
                refuse("labels", f"Label(s) {', '.join(bad)} are not declared for this project in "
                                 ".specitout/sdd.json (R-ISSUE-010).")
    if "spec-refs" in changed and not after.get("spec-refs"):
        lifecycle = m.lifecycle_of(after.get("labels"))
        if m.requires_spec_refs_at_creation(t, p.kind_for(t) == "implementation") or (t == "bug" and lifecycle in m.BUG_POST_DIAGNOSIS):
            refuse("spec-refs", f"It removes every spec reference from {m._a(t or 'implementation')} issue, "
                                "which must cite the spec pages it concerns (R-ISSUE-008).")
    checks = {"priority": lambda v: m.validate_priority(v),
              "depends-on": lambda v: m.validate_depends_on(v, project_name=p.name, self_id=n),
              "links": lambda v: m.validate_links(v)}
    for f, check in checks.items():
        if f in changed:
            try:
                check(after.get(f))
            except m.IssueError as err:
                refuse(f, str(err)[:1].upper() + str(err)[1:] + ".")
    if "state-reason" in changed and norm("state-reason", after.get("state-reason")) not in STATE_REASONS:
        refuse("state-reason", f"{after.get('state-reason')!r} is not a state reason; expected "
                               "completed, not_planned or reopened.")
    return out


# ── phase A: merge one issue ────────────────────────────────────────────────

@dataclass
class Plan:
    """What phase B pushes for one issue, with the values decided in phase A."""
    n: int
    fields: dict = field(default_factory=dict)        # field -> local value to push
    forge_now: dict = field(default_factory=dict)     # the forge's values, for metadata fill
    hidden: dict = field(default_factory=dict)        # the body's hidden block, kept as is
    comments: list = field(default_factory=list)      # [(number, body, actor)] in order

    def __bool__(self):
        return bool(self.fields or self.comments)


@dataclass
class Report:
    n: int
    created: bool = False
    adopted: bool = False
    pulled: list = field(default_factory=list)
    pushed: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    frozen: list = field(default_factory=list)
    comments_pulled: int = 0
    comments_pushed: int = 0
    renumbered: list = field(default_factory=list)
    deleted_on_forge: list = field(default_factory=list)
    error: str | None = None

    def as_dict(self) -> dict:
        out = {"id": self.n}
        for k, v in self.__dict__.items():
            if k != "n" and v not in (False, None, [], 0):
                out[k] = v
        return out

    @property
    def active(self) -> bool:
        return len(self.as_dict()) > 1


def write_if_changed(store: LocalStore, doc: Doc, name: str, order: list[str]) -> list[str]:
    path = store.dir / name
    text = fmx.render(order, doc.values, doc.raw, doc.body)
    if path.exists() and path.read_text() == text:
        return []
    store._atomic_write(path, text)
    return [name]


def _same_text(a, b) -> bool:
    return _text(a) == _text(b)


def _forge_comment_values(n: int, c: int, com: dict) -> dict:
    return {"issue": n, "id": c, **{k: v for k, v in com.items() if not k.startswith("_")}}


def merge_comments(store: LocalStore, n: int, regular: list[dict], new_local: list[tuple],
                   report: Report) -> tuple[list[str], list[tuple]]:
    """Reconcile one issue's thread. Returns (changed file names, unpushed [(c, body, actor)]).

    The forge's comments keep the forge's order. Local comments not yet pushed — including
    the conflict and refusal comments this sync is adding — follow them, and are renumbered
    when a forge comment has taken their place. A pushed comment is never renumbered, and one
    deleted on the forge is kept here and reported (R-ISSUE-025, R-ISSUE-005)."""
    changed: list[str] = []
    docs = {c: read_doc(store.comment_path(n, c)) for c in store.comment_numbers(n)}
    pushed = {c: d for c, d in docs.items() if d.values.get("forge-id") is not None}
    unpushed = [d for c, d in sorted(docs.items()) if c not in pushed]
    by_fid = {str(d.values["forge-id"]): c for c, d in pushed.items()}
    unmatched = [f for f in regular if str(f["forge-id"]) not in by_fid]
    # A comment pushed by a sync that stopped before recording it: recognise it by its body
    # and actor rather than import it a second time.
    for d in list(unpushed):
        hit = next((f for f in unmatched if f.get("created-by") == d.values.get("created-by")
                    and _same_text(f.get("_body"), d.body)), None)
        if hit is None:
            break
        d.values["forge-id"] = str(hit["forge-id"])
        changed += write_if_changed(store, d, store.comment_path(n, d.values["id"]).name, m.COMMENT_KEY_ORDER)
        unmatched.remove(hit)
        unpushed.remove(d)
        pushed[d.values["id"]] = d
        by_fid[str(hit["forge-id"])] = d.values["id"]
    for com in regular:
        c = by_fid.get(str(com["forge-id"]))
        if c is None:
            continue
        d = pushed[c]
        changed += write_if_changed(store, Doc(values=_forge_comment_values(n, c, com), raw=d.raw,
                                               body=com.get("_body") or ""),
                                    store.comment_path(n, c).name, m.COMMENT_KEY_ORDER)
    forge_ids = {str(f["forge-id"]) for f in regular}
    report.deleted_on_forge += sorted(c for fid, c in by_fid.items() if fid not in forge_ids)
    first = (max(pushed) + 1) if pushed else 1
    ts = now()
    local = unpushed + [Doc(values={"issue": n, "id": None, "created": ts, "created-by": actor,
                                    "modified": ts, "modified-by": [actor]}, body=body)
                        for body, actor in new_local]
    start = first + len(unmatched)
    # Every unpushed file whose number changes is moved out of the way before anything is
    # written, so no write can land on a file that is about to move.
    for i, d in enumerate(local):
        old, target = d.values.get("id"), start + i
        if old is not None and old != target:
            path = store.comment_path(n, old)
            if path.exists():
                path.unlink()
                changed.append(path.name)
            report.renumbered.append({"from": old, "to": target})
    for i, com in enumerate(unmatched):
        c = first + i
        changed += write_if_changed(store, Doc(values=_forge_comment_values(n, c, com),
                                               body=com.get("_body") or ""),
                                    comment_filename(n, c), m.COMMENT_KEY_ORDER)
        report.comments_pulled += 1
    out = []
    for i, d in enumerate(local):
        c = start + i
        d.values["id"] = c
        changed += write_if_changed(store, d, comment_filename(n, c), m.COMMENT_KEY_ORDER)
        out.append((c, d.body, d.values.get("created-by")))
    return sorted(set(changed)), out


def compute_pending(store: LocalStore, n: int, doc: Doc, keep=()) -> list[str]:
    """Fields recorded on the branch but not yet on the forge, then unpushed comments.

    `keep`: conflicted fields that a client write has resolved and sync has not yet pushed.
    A conflicted field is otherwise not pending: it is waiting on a person, not on the forge."""
    base = doc.values.get("baseline") or {}
    conf = doc.values.get("conflicts") or {}
    local = local_values(doc)
    out = [f for f in SYNC_FIELDS if f not in conf and norm(f, local[f]) != stored(f, base.get(f))]
    out += [f for f in keep if f in conf and f not in out]
    for c in store.comment_numbers(n):
        if read_doc(store.comment_path(n, c)).values.get("forge-id") is None:
            out.append(f"comment-{c}")
    return out


def prepare_write(doc: Doc) -> None:
    """Before a client write changes a forge-backed issue. An issue the one-way sync wrote has
    no baseline yet; its values as they stand are the last state both sides agreed on, so they
    become the baseline — otherwise the first two-way sync would adopt the forge's state and
    discard the write."""
    if doc.values.get("forge") and "baseline" not in doc.values:
        doc.values["baseline"] = baseline_of(local_values(doc))


def mark_written(store: LocalStore, n: int, doc: Doc, fields) -> None:
    """After a client write changes a forge-backed issue: record what is pending. A write to
    a conflicted field is the resolution of that conflict (R-ISSUE-025), which the next sync
    reads from `pending`."""
    if not doc.values.get("forge"):
        return
    keep = {str(x) for x in doc.values.get("pending") or []} | set(fields)
    _set_sync_state(doc, doc.values.get("baseline") or {}, dict(doc.values.get("conflicts") or {}),
                    compute_pending(store, n, doc, keep=sorted(keep)))


def _set_sync_state(doc: Doc, baseline: dict, conflicts: dict, pending: list[str]) -> None:
    doc.values["baseline"] = baseline
    if conflicts:
        doc.values["conflicts"] = conflicts
    else:
        doc.values.pop("conflicts", None)
        doc.raw.pop("conflicts", None)
    if pending:
        doc.values["pending"] = pending
    else:
        doc.values.pop("pending", None)
        doc.raw.pop("pending", None)


def _mirror(doc: Doc, fi: dict) -> None:
    for k in MIRRORED:
        if k in fi:
            doc.values[k] = fi[k]


def _new_issue_doc(store: LocalStore, fi: dict, fv: dict) -> Doc:
    values = {k: v for k, v in fi.items() if not k.startswith("_")}
    for f in SYNC_FIELDS:
        if f != "body":
            values[f] = fv[f]
    path = store.dir / issue_filename(fi["id"])
    raw = read_doc(path).raw if path.exists() else {}
    return Doc(values=values, raw=raw, body=fv["body"])


def reconcile(store: LocalStore, p, fi: dict, fcomments: list[dict], *, held: bool,
              pull_only: bool, keeper: Gatekeeper | None) -> tuple[list[str], Report, Plan, bool]:
    """Phase A for one issue. Caller holds the store lock. Returns (changed issue-dir file
    names, report, push plan, settled) — `settled` when both sides fully agree, so the next
    sync may skip the issue while the forge reports it unchanged."""
    n = fi["id"]
    report, plan = Report(n), Plan(n)
    meta_comments, regular = split_comments(fcomments)
    fv = forge_values(fi, meta_comments)
    plan.forge_now, plan.hidden = dict(fv), dict(fi.get("_meta") or {})
    path = store.dir / issue_filename(n)

    if not path.exists() or "baseline" not in read_doc(path).values:
        # A new forge issue, or the first two-way sync of a branch the one-way sync wrote:
        # until now nothing else wrote the branch, so it holds nothing the forge lacks, and
        # the forge's state is adopted as the baseline (R-ISSUE-024).
        report.created, report.adopted = not path.exists(), path.exists()
        doc = _new_issue_doc(store, fi, fv)
        if path.exists():
            old = read_doc(path)
            doc.values = {**{k: v for k, v in old.values.items() if k not in SYNC_FIELDS}, **doc.values}
            for k in ("modified", "modified-by", "created", "created-by", "type", "anchor"):
                if old.values.get(k) is not None:
                    doc.values[k] = old.values[k]
        if doc.values.get("anchor") is None:
            doc.values.pop("anchor", None)
        changed_c, unpushed = merge_comments(store, n, regular, [], report)
        _set_sync_state(doc, baseline_of(local_values(doc)), {},
                        [f"comment-{c}" for c, _, _ in unpushed])
        changed = write_if_changed(store, doc, path.name, m.ISSUE_KEY_ORDER) + changed_c
        return changed, report, Plan(n), not unpushed

    doc = read_doc(path)
    base = {f: stored(f, (doc.values.get("baseline") or {}).get(f)) for f in SYNC_FIELDS}
    conf = dict(doc.values.get("conflicts") or {})
    intent = {str(x) for x in doc.values.get("pending") or []}
    local = local_values(doc)
    nl = {f: norm(f, local[f]) for f in SYNC_FIELDS}
    nr = {f: norm(f, fv[f]) for f in SYNC_FIELDS}
    candidates: dict = {}
    to_push: list[str] = []
    new_conflicts: list[str] = []
    keep: list[str] = []

    for f in SYNC_FIELDS:
        if f in conf:
            if norm(f, conf[f]) != nr[f]:
                # The forge moved again since the conflict was recorded.
                if nl[f] == nr[f]:
                    del conf[f]
                    base[f] = nl[f]
                elif held:
                    report.frozen.append(f)
                else:
                    conf[f] = fv[f]
                    new_conflicts.append(f)
                continue
            if f in intent:
                # Resolved by an ordinary client write since: the forge's side is now the
                # agreed starting point, and the written value goes out like any local change.
                del conf[f]
                base[f] = nr[f]
            elif nl[f] == nr[f]:
                del conf[f]
                base[f] = nl[f]
                continue
            else:
                continue
        if nl[f] == nr[f]:
            base[f] = nl[f]
            continue
        if nl[f] == base[f]:
            if held:
                # A queue run holds the issue: the forge's change waits on the forge, and is
                # compared at the first sync after the lock is released (R-ISSUE-025).
                report.frozen.append(f)
            else:
                candidates[f] = fv[f]
        elif nr[f] == base[f]:
            to_push.append(f)
        else:
            conf[f] = fv[f]
            new_conflicts.append(f)

    new_local: list[tuple] = []
    if candidates:
        after = {**local, **candidates}
        refused = gate(p, n, doc.values.get("type"), local, after, set(candidates),
                       len(store.comment_numbers(n)) + len(regular), keeper)
        for f, why in refused.items():
            candidates.pop(f)
            report.refused.append({"field": f, "reason": why})
            if not pull_only:
                to_push.append(f)       # restore the forge to the branch's value
                new_local.append((refusal_comment(f, why, p.backend), SYNC_ACTOR))
        if candidates.get("state") == "closed":
            doc.values["closed"], doc.values["closed-by"] = fi.get("closed"), fi.get("closed-by")
        elif candidates.get("state") == "open":
            doc.values["closed"], doc.values["closed-by"] = None, None
        for f, v in candidates.items():
            _apply(doc, f, v)
            base[f] = nr[f]
            report.pulled.append(f)
        if candidates:
            doc.values["modified"] = fi.get("modified") or doc.values.get("modified")
    for f in new_conflicts:
        report.conflicts.append(f)
        new_local.append((conflict_comment(f, local[f], fv[f], p.backend), SYNC_ACTOR))
    # A write recorded before the conflict was found is the cause of the conflict, not its
    # resolution: only a write made after it is marked resolves it.
    keep = [f for f in conf if f in intent and f not in new_conflicts]

    _mirror(doc, fi)
    changed_c, unpushed = merge_comments(store, n, regular, new_local, report)
    if not pull_only:
        merged = local_values(doc)
        plan.fields = {f: merged[f] for f in SYNC_FIELDS if f in to_push}
        plan.comments = unpushed
    _set_sync_state(doc, base, conf, [])
    pending = compute_pending(store, n, doc, keep)
    if pending:
        doc.values["pending"] = pending
    changed = write_if_changed(store, doc, path.name, m.ISSUE_KEY_ORDER) + changed_c
    settled = not (plan or conf or report.frozen or pending)
    return changed, report, plan, settled


# ── phase B: push ───────────────────────────────────────────────────────────

@dataclass
class Pushed:
    n: int
    fields: dict = field(default_factory=dict)        # field -> value now on the forge
    comments: dict = field(default_factory=dict)      # number -> (forge id, body)
    error: str | None = None


def execute(client, p, plan: Plan) -> Pushed:
    """Push one issue's plan. Stops at the first failure: what was not pushed stays pending."""
    out = Pushed(plan.n)
    n, fields = plan.n, plan.fields
    try:
        patch = {}
        for f in PATCH_FIELDS:
            if f in fields:
                patch[f] = fields[f]
        if "body" in patch:
            # The hidden block is carried over unchanged: it is never rewritten after creation.
            patch["body"] = forgemod.embed_meta(fields["body"] or "", plan.hidden)
        if "assignees" in patch:
            patch["assignees"] = list(fields["assignees"] or [])
        if p.backend == "github" and patch.get("state") == "closed":
            reason = norm("state-reason", fields.get("state-reason", plan.forge_now.get("state-reason")))
            if reason in m.CLOSE_REASONS:
                patch["state_reason"] = reason
        if patch:
            client.edit(n, {k: v for k, v in patch.items()})
            out.fields.update({f: fields[f] for f in PATCH_FIELDS if f in fields})
        if "labels" in fields:
            client.set_labels(n, _ordered_labels(fields["labels"]))
            out.fields["labels"] = fields["labels"]
        meta_push = [f for f in META_FIELDS if f in fields]
        if meta_push:
            # Every metadata field is written, so the comment reads as the full set; a field
            # not being pushed carries the forge's own value and so stays as it is there.
            values = {f: (fields[f] if f in fields else plan.forge_now.get(f)) for f in META_FIELDS}
            client.add_comment(n, render_metadata(values), SYNC_ACTOR)
            out.fields.update({f: fields[f] for f in meta_push})
        for c, body, actor in plan.comments:
            fid = client.add_comment(n, body, actor or SYNC_ACTOR)
            if fid is None:
                raise m.IssueError(f"{p.backend} did not return an id for comment {c} on #{n}")
            out.comments[c] = (fid, body)
    except m.IssueError as err:
        out.error = str(err)
    return out


# ── phase C: record what was pushed ─────────────────────────────────────────

def record(store: LocalStore, pushed: Pushed, report: Report) -> list[str]:
    """Caller holds the store lock. The baseline moves to the value pushed, whatever the
    branch holds now: a write made meanwhile is then simply pending, and goes next time."""
    n = pushed.n
    changed = []
    for c, (fid, body) in pushed.comments.items():
        path = store.comment_path(n, c)
        if not path.exists():
            continue
        d = read_doc(path)
        if d.values.get("forge-id") is None and _same_text(d.body, body):
            d.values["forge-id"] = str(fid)
            changed += write_if_changed(store, d, path.name, m.COMMENT_KEY_ORDER)
            report.comments_pushed += 1
    path = store.dir / issue_filename(n)
    doc = read_doc(path)
    base = dict(doc.values.get("baseline") or {})
    for f, v in pushed.fields.items():
        base[f] = norm(f, v)
        report.pushed.append(f)
    intent = [str(x) for x in doc.values.get("pending") or []]
    _set_sync_state(doc, base, dict(doc.values.get("conflicts") or {}), [])
    pending = compute_pending(store, n, doc, keep=intent)
    if pending:
        doc.values["pending"] = pending
    changed += write_if_changed(store, doc, path.name, m.ISSUE_KEY_ORDER)
    if pushed.error:
        report.error = pushed.error
    return changed


# ── orchestration ───────────────────────────────────────────────────────────

@contextlib.contextmanager
def sync_lock(store: LocalStore, timeout: float = SYNC_LOCK_TIMEOUT):
    """One sync of a project at a time — the app's timer and a CLI run must not both push.
    Separate from the write lock, which a sync holds only while it touches files."""
    path = Path(str(store.worktree_target) + ".sync.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    deadline = time.monotonic() + timeout
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise m.IssueError("another sync of this project is still running; retry shortly") from None
                time.sleep(0.1)
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _commit(store: LocalStore, names: list[str], message: str) -> str:
    if not names:
        return ""
    return gitops.commit(store.wt, [f"issues/{x}" for x in sorted(set(names))], message)


def _settled_locally(store: LocalStore, n: int) -> bool:
    path = store.dir / issue_filename(n)
    if not path.exists():
        return False
    doc = read_doc(path)
    if "baseline" not in doc.values or doc.values.get("conflicts") or doc.values.get("pending"):
        return False
    return not compute_pending(store, n, doc)


def sync_issues(store: LocalStore, p, client, forge_issues: list[dict], *, pull_only: bool,
                seen: dict | None = None, fetch_comments=None) -> dict:
    """Run phases 0 (comments), A, B and C for the given forge issues.

    `seen`: what the previous sync recorded per issue, (updated, comment count); an issue the
    forge reports unchanged, and that has nothing local to push, is skipped without fetching
    its comments. Returns the per-issue reports and the new `seen` marks."""
    seen = seen or {}
    fetch_comments = fetch_comments or client.list_comments
    work = []
    marks: dict = {}
    for fi in forge_issues:
        n = fi["id"]
        mark = (fi.get("modified"), fi.get("_comments"))
        if seen.get(n) == mark and _settled_locally(store, n):
            continue
        work.append((fi, fetch_comments(n), mark))

    keeper = Gatekeeper(client, p)
    reports: dict[int, Report] = {}
    plans: list[Plan] = []
    with store.locked():
        entries = wq.entries_of(store.read_queue().values)
        changed = []
        for fi, fcomments, mark in work:
            held = wq.active_entry(entries, fi["id"]) is not None
            names, report, plan, settled = reconcile(store, p, fi, fcomments, held=held,
                                                     pull_only=pull_only, keeper=keeper)
            changed += names
            reports[fi["id"]] = report
            marks[fi["id"]] = mark if settled else None
            if plan:
                plans.append(plan)
        commit_a = _commit(store, changed, f"Sync {len(work)} issue(s) from {p.backend} {p.owner}/{p.repo}"
                                           f"{' (pull only)' if pull_only else ''}\n\nActor: sync")
    commit_c = ""
    if plans:
        results = [execute(client, p, plan) for plan in plans]
        with store.locked():
            changed = []
            for res in results:
                changed += record(store, res, reports[res.n])
            commit_c = _commit(store, changed, f"Sync: record {len(results)} issue(s) pushed to "
                                               f"{p.backend} {p.owner}/{p.repo}\n\nActor: sync")
    return {"reports": reports, "marks": marks, "commits": [c for c in (commit_a, commit_c) if c]}


def summarise(reports: dict) -> dict:
    rs = list(reports.values())
    return {
        "pulled": sum(len(r.pulled) + r.comments_pulled + (1 if r.created else 0) for r in rs),
        "pushed": sum(len(r.pushed) + r.comments_pushed for r in rs),
        "conflicted": sum(1 for r in rs if r.conflicts),
        "refused": sum(len(r.refused) for r in rs),
        "frozen": sum(1 for r in rs if r.frozen),
        "adopted": sum(1 for r in rs if r.adopted),
        "push_errors": [{"id": r.n, "error": r.error} for r in rs if r.error],
        "issues": [r.as_dict() for r in rs if r.active],
    }
