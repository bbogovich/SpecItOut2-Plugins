"""The commit indicator (R-ISSUE-029) — an issue's implementation state, derived from git.

A commit references an issue when the issue's `implemented-by` links cite it, or when its
message cites the issue's number (`#<n>`) in the project's repository. The indicator is the
count of those commits and the newest one's short SHA — *3 commits · 37d3e4d*, or *no
commits*. It is computed on every read and never stored, so relabelling an issue never
changes it.

"The project's repository" is every branch, remote branch and tag **except the `issues`
branch**, whose own commit messages ("issue #7: labels …") cite every issue by construction.

A message cites `#n` when the `#` is not glued to a preceding word — `(#7)` and `fixes #7`
do, `SpecItOut-Specification#7` does not, since that is another project's issue — or when it
is glued to this project's own name (`SpecItOut#7`).

The queue check flags a lifecycle label that contradicts the indicator, by the requirement's
three rules. Two of them depend on the thread: "verification evidence" is a comment that
speaks of verification (verified, verification, verify), and "a comment stating an
uncommitted change" is one that says uncommitted or not (yet) committed. Those are
heuristics over prose, and deliberately loose: the check exists to surface a label for a
person to look at, never to change one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .gitops import BRANCH, git
from .model import IMPLEMENTED_BY

# The requirement's three rules: labels that say "not implemented", labels that say "done".
NOT_IMPLEMENTED = ("triage", "under-review", "ready", "diagnosed")
IMPLEMENTED = ("implemented", "approved", "verified")
IN_REVIEW = "in-review"
FILTERS = ("with-commits", "without-commits", "contradicting")

_VERIFICATION = re.compile(r"\bverif(?:y|ied|ication)\b", re.IGNORECASE)
_UNCOMMITTED = re.compile(r"\b(?:uncommitted|not\s+(?:yet\s+)?committed)\b", re.IGNORECASE)
_SEP_COMMIT, _SEP_FIELD = "\x1e", "\x1f"


@dataclass
class Commit:
    sha: str
    short: str
    time: int
    subject: str
    cites: set[int] = field(default_factory=set)


class History:
    """One pass over the project's history: every commit, and the issue numbers it cites.

    Built once per invocation, so checking every open issue costs one `git log`, not one per
    issue."""

    def __init__(self, repo: Path, project_name: str):
        self.repo = repo
        self.cite_re = re.compile(r"(?:(?<![\w.-])|(?<=" + re.escape(project_name) + r"))#(\d+)(?!\d)")
        self.commits: dict[str, Commit] = {}
        self.by_issue: dict[int, list[str]] = {}
        out = git(repo, "log", f"--exclude={BRANCH}", "--branches", f"--exclude=*/{BRANCH}", "--remotes",
                  "--tags", "--abbrev=7",
                  f"--format=%H{_SEP_FIELD}%h{_SEP_FIELD}%ct{_SEP_FIELD}%s{_SEP_FIELD}%B{_SEP_COMMIT}",
                  check=False)
        for record in out.split(_SEP_COMMIT):
            parts = record.strip("\n").split(_SEP_FIELD)
            if len(parts) != 5 or not parts[0]:
                continue
            sha, short, ts, subject, message = parts
            cites = {int(x) for x in self.cite_re.findall(message)}
            self.commits[sha] = Commit(sha, short, int(ts or 0), subject, cites)
            for n in cites:
                self.by_issue.setdefault(n, []).append(sha)

    def resolve(self, target: str) -> Commit | None:
        """The commit an `implemented-by` target names, if it exists in this repository."""
        target = (target or "").strip()
        if not re.fullmatch(r"[0-9a-fA-F]{4,40}", target):
            return None
        for sha, c in self.commits.items():
            if sha.startswith(target.lower()):
                return c
        full = git(self.repo, "rev-parse", "--verify", "--quiet", f"{target}^{{commit}}", check=False)
        if not full:
            return None
        line = git(self.repo, "log", "-1", "--abbrev=7", f"--format=%H{_SEP_FIELD}%h{_SEP_FIELD}%ct{_SEP_FIELD}%s",
                   full, check=False)
        parts = line.split(_SEP_FIELD)
        if len(parts) != 4:
            return None
        c = Commit(parts[0], parts[1], int(parts[2] or 0), parts[3])
        self.commits.setdefault(c.sha, c)
        return c

    def indicator(self, n: int, links) -> dict:
        """The commit indicator for issue `n`: count, newest short SHA, and the commits."""
        found: dict[str, tuple[Commit | None, str, str]] = {}
        for link in links or []:
            if not isinstance(link, dict) or link.get("rel") != IMPLEMENTED_BY:
                continue
            target = str(link.get("target") or "").strip()
            if not target:
                continue
            c = self.resolve(target)
            key = c.sha if c else f"unresolved:{target}"
            found.setdefault(key, (c, "implemented-by", target))
        for sha in self.by_issue.get(n, []):
            found.setdefault(sha, (self.commits[sha], "message", sha))
        items = []
        for c, source, target in found.values():
            if c is None:
                items.append({"sha": None, "short": target[:7], "time": None, "subject": None,
                              "source": source, "resolved": False})
            else:
                items.append({"sha": c.sha, "short": c.short, "time": c.time, "subject": c.subject,
                              "source": source, "resolved": True})
        items.sort(key=lambda i: (i["time"] is not None, i["time"] or 0), reverse=True)
        newest = items[0]["short"] if items else None
        count = len(items)
        text = "no commits" if not count else f"{count} commit{'s' if count != 1 else ''} · {newest}"
        return {"count": count, "newest": newest, "text": text, "commits": items}


def contradiction(lifecycle: str | None, indicator: dict, thread: list[str]) -> str | None:
    """Why this label contradicts the indicator, or None (R-ISSUE-029's three rules)."""
    has = indicator["count"] > 0
    if lifecycle in NOT_IMPLEMENTED and has:
        return (f"labelled {lifecycle!r} — filed or labelled as not implemented — but it has "
                f"referencing commits: {indicator['text']}")
    if lifecycle in IMPLEMENTED and not has and not any(_VERIFICATION.search(b or "") for b in thread):
        return (f"labelled {lifecycle!r} with no referencing commit and no verification evidence "
                "in the thread")
    if lifecycle == IN_REVIEW and not has and not any(_UNCOMMITTED.search(b or "") for b in thread):
        return "labelled 'in-review' with no referencing commit and no comment stating an uncommitted change"
    return None


def matches_filter(want: str, indicator: dict, reason: str | None) -> bool:
    if want == "with-commits":
        return indicator["count"] > 0
    if want == "without-commits":
        return indicator["count"] == 0
    return reason is not None
