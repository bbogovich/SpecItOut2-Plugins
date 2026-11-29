---
id: R-ISSUE-029
title: Commit indicator and queue check
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 077a87ecf3e2
source: [F-ISSUE-8]
constrained_by: [A-ISSUE-11]
order: 29
reverse_engineered: true
---

C1: A commit MUST count for issue n when one of the issue's `implemented-by` links resolves to it, or when its message cites `#n` with the `#` not preceded by a word character, `.` or `-`, or preceded by the project's own name.
C2: Commits MUST be read from every branch, remote branch and tag except the `issues` branch, in one `git log` per invocation.
C3: The commit indicator MUST give `count`, the `newest` short SHA, `text` (`no commits`, or `<n> commit(s) · <sha>`) and the `commits`, a commit cited by both a link and its message counting once, and an unresolvable link listed as unresolved.
C4: The commit indicator MUST be computed on every read and never stored.
C5: `sio issues queue --check` MUST flag an open implementation issue labelled `triage`, `under-review`, `ready` or `diagnosed` that has commits.
C6: It MUST flag one labelled `implemented`, `approved` or `verified` with no commit and no comment mentioning verify, verified or verification.
C7: It MUST flag one labelled `in-review` with no commit and no comment saying uncommitted, not committed or not yet committed.
C8: `--check --indicator with-commits|without-commits|contradicting` MUST narrow the listed issues; `--indicator` without `--check`, and `--check` with `--state`, MUST be usage errors.
C9: In a project without an implementation tier, `--check` MUST report no issue checked.
