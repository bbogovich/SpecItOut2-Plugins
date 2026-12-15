---
id: A-ISSUE-7
title: Work queue logic
status: active
version: 0.5.6
rev: 1
page: ARCH.ISSUE
slot: elements
hash: e683123fe88d
realizes: [F-ISSUE-5]
level: module
order: 7
reverse_engineered: true
refs: [A-ISSUE-2, A-ISSUE-4]
---

P1: provides: queue vocabulary (`ACTIONS`, `STATES`, `ACTIVE`, `HELD`, `ACTION_OUTCOMES`, `ACTION_ROLE`) and the gate `check_action_allowed` (`runtime/specitout/issues/workqueue.py`)
P2: provides: run ids (`new_run_id`, `unowned_run_id`, `run_pid`, `run_is_alive`), derived state (`is_stale`, `completed_by`, `issue_queue_state`, `report`) and ordering (`next_seq`, `dependency_order`, `first_unfinished`)
K1: The work queue logic MUST be pure logic over a list of entries; reading and writing `queue.md` is A-ISSUE-4's, and mutation A-ISSUE-2's.
