---
id: R-VIBE-011
title: Commit order and trailers
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 11
source: [F-VIBE-5]
requires: [R-VIBE-010]
constrained_by: [M-VIBE-3, ADR-VIBE-2]
reverse_engineered: true
hash: 66ff4ebd2a2d
pins: [specification@0.5.1]
---

C1: The commit subject MUST be `--summary`, with ` (#<issue>)` appended unless the summary already contains `#<issue>`.
C2: The spec refs MUST be the issue's `spec_refs` from the issue client followed by each `--spec-ref`, without duplicates; when the issue cannot be read, the result MUST say so in `issue_client` and the commit MUST go ahead.
C3: When documents changed, `vio commit` MUST commit the docs worktree first, the message carrying `Issue: #<n>` and one `Spec-Ref:` line per ref, and report its sha in `docs_commit`.
C4: When code changed, `vio commit` MUST then commit main with the trailers `Issue: #<n>`, `Docs: <docs sha>` (when a docs commit was made) and one `Spec-Ref:` per ref, and report its sha in `code_commit`.
C5: With `--no-doc-change REASON` and no docs commit, the code commit MUST carry `No-Doc-Change: <REASON>`.
C6: With `--refactor`, the code commit MUST carry `Refactor: yes`.
C7: The result MUST carry `issue`, `spec_refs`, `check: "OK"` and the tier `versions`.
