---
id: A-ISSUE-2
title: Issue operations
status: active
version: 0.7.3
rev: 2
page: ARCH.ISSUE
slot: elements
hash: e83e963ea5a9
realizes: [F-ISSUE-1, F-ISSUE-3, F-ISSUE-4, F-ISSUE-5, F-ISSUE-9]
level: module
order: 2
reverse_engineered: true
refs: [A-ISSUE-11, A-ISSUE-3, A-ISSUE-4, A-ISSUE-5, A-ISSUE-7, A-ISSUE-8, A-ISSUE-9]
---

P1: provides: the issue operations `list_issues`, `show`, `comments`, `labels`, `provision_labels`, `create`, `comment`, `label`, `edit`, `edit_comment`, `close`, `reopen`; the reads and `provision_labels` are in `runtime/specitout/issues/api.py`, the writes in `issue_write.py`
P2: provides: the queue operations `queue`, `queue_check`, `enqueue`, `dispatch`, `queue_start`, `queue_finish`, `cancel`, `resume` (`runtime/specitout/issues/queue_api.py`)
P3: provides: `sync`, `sync_status`, and the note operations `notes_list`, `notes_add`, `notes_edit`, `notes_promote` (`notes.py`; `sync` and `sync_status` stay in `api.py`)
P4: provides: `Context`, holding the configuration, one index connection and project resolution for one invocation, with the helpers the operation modules share (`_ctx.py`)
P5: provides: `api.py` as the one import point: every public name keeps its name there, re-exported from `issue_write.py`, `queue_api.py`, `notes.py`, `_ctx.py` and `store.py`; a private helper is re-exported only where a caller or test reaches it through `api` (`_mutate_local`), and the others are imported from their own modules
U1: uses A-ISSUE-3 — validation and the lifecycle rules
U2: uses A-ISSUE-4 — reads and locked writes on the branch
U3: uses A-ISSUE-5 — summaries and filters
U4: uses A-ISSUE-7 — queue vocabulary, gates and derived state
U5: uses A-ISSUE-9 — pushing after a write, and two-way sync
U6: uses A-ISSUE-8 — creation on the forge and label checks
U7: uses A-ISSUE-11 — the commit indicator
K1: Each operation MUST return a JSON-serialisable dict and raise `IssueError` for anything it refuses.
K2: Each write MUST commit to the branch before it updates the index or pushes, and MUST NOT report failure for a step after the commit.
K3: The queue lock and the queue gates MUST be checked here, not in a front end, so every caller inherits them.
