---
id: A-ISSUE-5
title: Issue index
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: e42aa7ed1898
realizes: [F-ISSUE-1, F-ISSUE-4]
level: module
order: 5
reverse_engineered: true
---

P1: provides: `connect`, `reindex_project`, `upsert_issue`, `query`, `summary`, `issue_row`, `comment_rows`, note and anchor lookups, `record_sync`, `sync_status`, `forge_seen`, `touch_queue` (`runtime/specitout/issues/index.py`)
D1: owns: the SQLite database at `issues.db` — tables `projects`, `workspace_members`, `issues`, `comments`, `labels`, `relations`, `anchors`, `notes`, `forge_seen` and the FTS5 table `issues_fts`
K1: The issue index MUST hold nothing that cannot be rebuilt from the branches, apart from the sync outcome and the forge-seen cache.
