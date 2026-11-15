"""The `issues` branch as a file store (app/formats/local-issue-format.md).

Invariants this module exists to hold:
- one file per issue (`issue-NNNNN.md`) and per comment (`issue-NNNNN-CC.md`);
- ordering is numeric, never lexical — comment 100 sorts after comment 11;
- writes are atomic (temp file in the same directory, then rename);
- one commit per mutation, with the actor in the message;
- a single writer per project, via an exclusive lock held across read-modify-commit;
- unknown frontmatter keys survive every rewrite verbatim;
- a page note (`notes/note-NNNNN.md`) is written once; the one later change is setting
  `promoted-to`, exactly once;
- the work queue is one file, `queue.md`, at the root of the branch, rewritten whole and
  committed like any other change (R-ISSUE-015).
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import re
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import frontmatter as fmx
from . import gitops
from . import workqueue as wq
from .model import COMMENT_KEY_ORDER, ISSUE_KEY_ORDER, NOTE_KEY_ORDER, IssueError

ISSUE_RE = re.compile(r"^issue-(\d{5,})\.md$")
COMMENT_RE = re.compile(r"^issue-(\d{5,})-(\d{2,})\.md$")
NOTE_RE = re.compile(r"^note-(\d{5,})\.md$")
DIR = "issues"
NOTES_DIR = "notes"


def issue_filename(n: int) -> str:
    return f"issue-{n:05d}.md"


def comment_filename(n: int, c: int) -> str:
    return f"issue-{n:05d}-{c:02d}.md"


def note_filename(n: int) -> str:
    return f"note-{n:05d}.md"


@dataclass
class Doc:
    values: dict
    raw: dict = field(default_factory=dict)
    body: str = ""
    path: str = ""


def read_doc(path: Path) -> Doc:
    try:
        text = path.read_text()
    except OSError as err:
        raise IssueError(f"cannot read {path}: {err}") from err
    try:
        fm_src, body = fmx.split(text)
        values, raw = fmx.parse(fm_src)
    except fmx.FrontmatterError as err:
        raise IssueError(f"{path.name}: {err}") from err
    return Doc(values=values, raw=raw, body=body, path=str(path))


class LocalStore:
    """File access to one project's issues worktree. Call `open()` before use."""

    def __init__(self, repo_root: Path, worktree: Path, lock_timeout: float | None = None):
        self.repo_root = repo_root
        self.worktree_target = worktree
        self.wt: Path | None = None
        self.lock_timeout = float(os.environ.get("SPECITOUT_LOCK_TIMEOUT", "10")) \
            if lock_timeout is None else lock_timeout

    def open(self) -> "LocalStore":
        self.wt = gitops.ensure_worktree(self.repo_root, self.worktree_target)
        (self.wt / DIR).mkdir(exist_ok=True)
        return self

    @property
    def dir(self) -> Path:
        assert self.wt is not None, "LocalStore.open() not called"
        return self.wt / DIR

    @property
    def notes_dir(self) -> Path:
        assert self.wt is not None, "LocalStore.open() not called"
        return self.wt / NOTES_DIR

    @property
    def lock_path(self) -> Path:
        return Path(str(self.worktree_target) + ".lock")

    @contextlib.contextmanager
    def locked(self):
        """Exclusive per-project lock, so the app and an agent CLI cannot interleave writes."""
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        deadline = time.monotonic() + self.lock_timeout
        try:
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise IssueError(
                            f"issue store for this project is locked by another writer "
                            f"({self.lock_path}); retry shortly") from None
                    time.sleep(0.05)
            yield
        finally:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    # ── reading ────────────────────────────────────────────────────────────
    def issue_ids(self) -> list[int]:
        ids = [int(m.group(1)) for f in self.dir.iterdir() if (m := ISSUE_RE.match(f.name))]
        return sorted(ids)

    def read_issue(self, n: int) -> Doc:
        path = self.dir / issue_filename(n)
        if not path.exists():
            raise IssueError(f"issue {n} does not exist")
        doc = read_doc(path)
        if doc.values.get("id") != n:
            # The filename and the id field disagree; the spec makes `id` authoritative,
            # but a silent disagreement is itself a defect worth refusing to paper over.
            raise IssueError(f"{path.name}: frontmatter id {doc.values.get('id')!r} does not match filename")
        return doc

    def comment_numbers(self, n: int) -> list[int]:
        out = []
        for f in self.dir.iterdir():
            m = COMMENT_RE.match(f.name)
            if m and int(m.group(1)) == n:
                out.append(int(m.group(2)))
        return sorted(out)   # numeric: 11 < 100, unlike the filenames as strings

    def comment_path(self, n: int, c: int) -> Path:
        # Tolerate a comment written with wider padding than the minimum.
        for f in self.dir.iterdir():
            m = COMMENT_RE.match(f.name)
            if m and int(m.group(1)) == n and int(m.group(2)) == c:
                return f
        return self.dir / comment_filename(n, c)

    def read_comments(self, n: int) -> list[Doc]:
        return [read_doc(self.comment_path(n, c)) for c in self.comment_numbers(n)]

    def note_ids(self) -> list[int]:
        if not self.notes_dir.is_dir():
            return []
        return sorted(int(m.group(1)) for f in self.notes_dir.iterdir() if (m := NOTE_RE.match(f.name)))

    def note_path(self, n: int) -> Path:
        for f in self.notes_dir.iterdir() if self.notes_dir.is_dir() else []:
            m = NOTE_RE.match(f.name)
            if m and int(m.group(1)) == n:
                return f
        return self.notes_dir / note_filename(n)

    # ── the work queue (R-ISSUE-015) ───────────────────────────────────────
    @property
    def queue_path(self) -> Path:
        assert self.wt is not None, "LocalStore.open() not called"
        return self.wt / wq.QUEUE_FILE

    def read_queue(self) -> Doc:
        """The project's queue. A project that has never queued anything has an empty one —
        an absent file is not an error, it is a queue with no entries."""
        if not self.queue_path.exists():
            return Doc(values={"version": wq.QUEUE_VERSION, "entries": []},
                       body=wq.QUEUE_BODY, path=str(self.queue_path))
        doc = read_doc(self.queue_path)
        doc.values.setdefault("version", wq.QUEUE_VERSION)
        doc.values.setdefault("entries", [])
        if doc.values["entries"] is None:
            doc.values["entries"] = []
        return doc

    def write_queue(self, doc: Doc, message: str) -> str:
        doc.values["entries"] = [wq.ordered_entry(e) for e in wq.entries_of(doc.values)]
        self._atomic_write(self.queue_path,
                           fmx.render(wq.QUEUE_KEY_ORDER, doc.values, doc.raw, doc.body or wq.QUEUE_BODY))
        return gitops.commit(self.wt, [wq.QUEUE_FILE], message)

    def read_note(self, n: int) -> Doc:
        path = self.note_path(n)
        if not path.exists():
            raise IssueError(f"note {n} does not exist")
        doc = read_doc(path)
        if doc.values.get("id") != n:
            raise IssueError(f"{path.name}: frontmatter id {doc.values.get('id')!r} does not match filename")
        return doc

    # ── writing (callers hold `locked()`) ──────────────────────────────────
    def _atomic_write(self, path: Path, text: str) -> None:
        fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w") as fh:
                fh.write(text)
            os.replace(tmp, path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise

    def write_issue(self, doc: Doc, message: str) -> str:
        n = doc.values["id"]
        path = self.dir / issue_filename(n)
        self._atomic_write(path, fmx.render(ISSUE_KEY_ORDER, doc.values, doc.raw, doc.body))
        return gitops.commit(self.wt, [f"{DIR}/{path.name}"], message)

    def write_comment(self, doc: Doc, message: str, new: bool) -> str:
        n, c = doc.values["issue"], doc.values["id"]
        path = self.comment_path(n, c) if not new else self.dir / comment_filename(n, c)
        if new and path.exists():
            raise IssueError(f"comment {c} on issue {n} already exists; comments are never overwritten")
        self._atomic_write(path, fmx.render(COMMENT_KEY_ORDER, doc.values, doc.raw, doc.body))
        return gitops.commit(self.wt, [f"{DIR}/{path.name}"], message)

    def write_new_note(self, doc: Doc, message: str) -> str:
        """A note is one new file, written once — never an overwrite (R-DOC-010)."""
        self.notes_dir.mkdir(exist_ok=True)
        path = self.notes_dir / note_filename(doc.values["id"])
        if path.exists():
            raise IssueError(f"note {doc.values['id']} already exists; notes are never overwritten")
        self._atomic_write(path, fmx.render(NOTE_KEY_ORDER, doc.values, doc.raw, doc.body))
        return gitops.commit(self.wt, [f"{NOTES_DIR}/{path.name}"], message)

    def set_note_promoted_to(self, n: int, issue: int, message: str) -> str:
        """The one change ever made to an existing note, and only once."""
        doc = self.read_note(n)
        if doc.values.get("promoted-to") not in (None, ""):
            raise IssueError(f"note {n} was already promoted to issue #{doc.values['promoted-to']}; "
                             "a note is promoted at most once")
        doc.values["promoted-to"] = issue
        path = self.note_path(n)
        self._atomic_write(path, fmx.render(NOTE_KEY_ORDER, doc.values, doc.raw, doc.body))
        return gitops.commit(self.wt, [f"{NOTES_DIR}/{path.name}"], message)
