---
id: R-ISSUE-024
title: Two-way forge sync
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: ef8515417f5d
source: [F-ISSUE-6]
requires: [R-ISSUE-006, R-ISSUE-021]
constrained_by: [A-ISSUE-9]
decisions: [ADR-ISSUE-1]
order: 24
reverse_engineered: true
---

C1: Sync MUST carry the title, body, state, state reason, labels, assignees, priority, dependencies, spec references, spec version, links and comments, and MUST copy milestone, locked and the forge number and URL from the forge.
C2: Each forge-backed issue file MUST keep under `baseline` the values both sides last agreed on, the body as `sha256:<hex digest>`.
C3: For each field, sync MUST do nothing when neither side changed it, take the forge's value when only the forge changed it (subject to R-ISSUE-025.C5), push the branch's value when only the branch changed it, and record a conflict when both did.
C4: Priority, dependencies, spec references, spec version, links and state reason MUST travel in metadata comments (M-ISSUE-6), one written whenever any of them is pushed and carrying all six; the newest metadata comment MUST win key by key.
C5: A metadata comment MUST be folded into the issue's fields and MUST NOT be imported as a comment.
C6: A body pushed by sync MUST keep the forge issue's hidden block unchanged.
C7: The first sync of an issue with no baseline MUST adopt the forge's values as the baseline, keeping the file's `created`, `modified`, `type` and `anchor`; a following sync with no changes on either side MUST write nothing.
C8: The forge's comments MUST keep the forge's order (created time, then numeric id); local comments not yet pushed MUST follow them, renumbered when needed; a pushed comment MUST never be renumbered.
C9: A comment deleted on the forge MUST be kept on the branch and reported under `deleted_on_forge`.
C10: A comment pushed by an interrupted sync MUST be recognised by its body and actor and not imported a second time.
C11: Sync MUST fetch first, then merge under the write lock in one commit, then push without the lock, then record under the lock in one commit; one sync per project MUST run at a time, others waiting up to 120 seconds on `<worktree>.sync.lock`.
C12: An issue the forge reports unchanged since the last sync, with nothing local to push, MUST be skipped without fetching its comments.
C13: The work queue and page notes MUST NOT be synchronised.
C14: The sync result MUST report per project `pulled`, `pushed`, `pending`, `conflicted`, `refused`, `frozen`, `adopted`, `details` and `commits`, plus `push_errors` and `missing_on_forge` when there are any.
