---
id: R-ISSUE-023
title: The issue index and reads
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 08200ae218a1
source: [F-ISSUE-1, F-ISSUE-4]
constrained_by: [A-ISSUE-5]
decisions: [ADR-ISSUE-2]
order: 23
reverse_engineered: true
---

C1: The issue index MUST be one SQLite database for every project, at `issues.db` in the global configuration (default `~/.claude/specitout/issues.sqlite`).
C2: The issue index MUST be rebuildable from the `issues` branches alone, and `sio issues sync --reindex` MUST rebuild it with no network access.
C3: The issue client MUST index a local project on its first read; a forge project's issues MUST enter the index only through sync.
C4: `list`, `show` and `comments` MUST be answered from the index, with no network request.
C5: `issues list` MUST return summaries only — `project`, `id`, `title`, `type`, `state`, `lifecycle`, `labels`, `spec_refs`, `priority`, `depends_on`, `comments` (a count), plus `anchor` and `sync` only when present — with `count`, state `open` and at most 200 by default.
C6: `issues list` MUST filter by `--state open|closed|all`, `--label`, `--type`, `--spec-ref` (a page also matching its `#` anchors), `--text` (each term quoted for full-text search), `--priority`, `--anchor-page`, `--sync pending|conflicted`, `--limit` and `--workspace`.
C7: `issues show` MUST add the state reason, spec version, dates, actors, forge fields, links, the derived `queue` and, for an implementation issue, the `commit_indicator`; with `--full` it MUST add the `body` and the `thread`.
C8: When the index update after a committed write fails, the issue client MUST mark the project for reindexing on its next read and report the committed state rather than an error.
C9: Every queue write MUST record its time in the index (`queue_changed`), and a read of an already-registered project MUST NOT write to the index, so a watcher of the database refreshes on changes only.
C10: Columns added after the first release MUST be added to an existing database when it is opened.
