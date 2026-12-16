---
id: R-ISSUE-031
title: Anchors and page notes
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 746bde694394
source: [F-ISSUE-9]
constrained_by: [A-ISSUE-2, A-ISSUE-3]
order: 31
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: An anchor MUST have exactly the keys `page`, `heading-path`, `block`, `quote` and `spec-version`, or `docs-commit` in place of `spec-version`.
C2: The issue client MUST refuse an anchor whose `page` is empty, absolute, or contains `\`, `..` or `#`; whose `heading-path` is not a list of non-empty strings; whose `block` is not `{type, index}` with a type of `heading`, `paragraph`, `list-item`, `table`, `code` or `requirement` and a zero-based integer index; or whose `quote` is not one line of at most 200 characters.
C3: The issue client MUST refuse a `spec-version` that is not `X.Y.Z`, a `docs-commit` that is not 7 to 40 hex digits, and a `docs-commit` anchor in a project without an implementation tier.
C4: An issue created with an anchor MUST store it in canonical key order and take its `spec-version` as the issue's unless one is given; an issue without one MUST have no `anchor` key.
C5: `sio notes add --page P --anchor-json A --body B` MUST write exactly one new file `notes/note-NNNNN.md` on the `issues` branch, refusing an anchor on another page and an empty body.
C6: `sio notes edit` MUST always be refused.
C7: `sio notes promote <n> --type T --title X` MUST create an issue with the note's body and anchor and a `promoted-from note:<n>` link, then set the note's `promoted-to` once; T MUST be `correction`, `requirement` or `clarification` in a specification project and `bug` on an implementation site.
C8: A retried promotion MUST find the issue by its link and only set `promoted-to`; promoting a promoted note MUST be refused.
C9: `sio notes list --page P` MUST return the page's notes from the index, reindexing them when their count differs from the branch.
