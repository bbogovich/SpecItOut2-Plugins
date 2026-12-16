---
id: R-VAULT-024
title: The daily event log and publishing to the app
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 24
source: [F-VAULT-8]
constrained_by: [A-VAULT-6]
reverse_engineered: true
hash: 3977e0a2ac31
pins: [specification@0.7.1]
---

C1: Every query a CLI query command runs, and every note a capture, memory or trouble command creates and every daily-log entry, MUST be appended as one JSON line to `<logs.dir>/vault-YYYY-MM-DD.jsonl` (local date; default directory `~/.claude/specitout/logs`), with a single `O_APPEND` write per line.
C2: A `query` event MUST carry `ts`, `vgVersion`, `pid`, `event`, `command`, `arguments`, `queryString`, `resultCount`, `results` (path, title, score, depth and, for a note reached by expansion, `viaPath` and `viaRel`), `durationMs`, `queryId`, `hubsSkipped` when any were skipped, `matchMode`, `matchesTotal` and `matchesReturned` for search and context, and `runId`, `sessionId` and `actor` when set (absent, never empty, otherwise).
C3: A `note_created` event MUST carry `command`, `path`, `noteType`, `title`, `linkCount` and `backlinked`.
C4: Log files whose name dates them more than `logs.retentionDays` (default 7) days ago MUST be deleted, at most once per process, and no file of another name MUST ever be touched.
C5: `logs.enabled: false` or `VG_LOG_ENABLED=0` MUST stop the log writing, and `VG_LOG_DIR` MUST move it.
C6: When `monitor.enabled` is true (the default), each event MUST also be posted to `http://127.0.0.1:<monitor.port>/events` (default port 4721) on a separate thread with a 250 ms timeout and no retry.
C7: Writing and publishing MUST never raise, print, change the exit code or delay the command's output; an absent receiver MUST be a non-event.
C8: A query served by `sio-vault serve` MUST be logged with `arguments.via` `"serve"`, after its response is written.
