---
id: R-VAULT-023
title: Query ids and relevance feedback
status: active
version: 0.10.4
rev: 2
page: VAULT.1
slot: reqs
order: 23
source: [F-VAULT-8]
constrained_by: [A-VAULT-6]
decisions: [ADR-VAULT-4]
reverse_engineered: true
hash: 7e932b6afbcd
pins: [specification@0.7.1]
---

C1: Each run of `search`, `context`, `neighborhood`, `path` and `route` from the CLI MUST get a `queryId` of the form `q<YYYYMMDD>-<HHMMSS>-<six hexadecimal digits>`, printed as the first member of its output, also when the query is refused for an unknown keyword or project.
C2: The query log MUST record, in its own SQLite database (`logDb`, `VG_LOG_DB`, default `~/.specitout/vault-log.sqlite`) apart from the index, each query's text, options, keyword, store, retrieval mode, match mode, ranking, best similarity, weak match, duration, session (`CLAUDE_CODE_SESSION_ID`, else `CLAUDE_SESSION_ID`, else `SPECITOUT_RUN`), actor (`SPECITOUT_ACTOR`) and error, and every returned note with its rank and role (`match` or `context`).
C3: `VG_LOG_ENABLED=0` MUST record nothing, and a failure to record MUST never fail the query.
C4: `sio-vault feedback <queryId> --question "<need>" --useful <note>… | --none | --absent [--note N]` MUST record which of the query's results were useful and print `{queryId, returned, useful, relevant}`, with `absent: true` for `--absent`.
C5: `feedback` MUST be refused with exit 2 for a missing id, an id not in the log, a missing `--question`, a question that asks whether the results helped or only restates the query's terms, a note not among the query's results, and a call giving both or neither of `--useful` and `--none` / `--absent`.
C6: A `read` of a note MUST be recorded as a read, tied to the query named by `--query-id` or else to the same session's latest query of the last 60 minutes that returned the note, and MUST NOT count as feedback.
C7: A created note MUST be recorded as a capture with its session, so that a query reported `--none` and followed in the same session within 120 minutes by a capture counts as a correct absence; `feedback backfill-captures` MUST record earlier captures from the event logs.
C8: `feedback stats [--days N] [--by retrieval|command|keyword|store|ranking|day]` and `feedback recent [--limit N] [--days N]` MUST report from the query log (default 7 days, 50 rows), leaving out actors whose name starts with `test` unless `--include-tests`.
C9: `feedback recent` MUST show each query's project scope (`project`, the ids given to `--project` as a list, `[]` when unscoped) beside its keyword, and `feedback stats --by project` MUST group the queries by that scope, several ids joined by commas and unscoped queries under `""`.
