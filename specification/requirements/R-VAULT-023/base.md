---
id: R-VAULT-023
title: Query ids and relevance feedback
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 23
source: [F-VAULT-8]
constrained_by: [A-VAULT-6]
decisions: [ADR-VAULT-4]
reverse_engineered: true
hash: 28dadecf9733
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
<!-- file: TC-1.md -->
---
id: TC-1
title: Ids and the transaction record
verifies: [C1, C2, C4, C5]
---

`runtime/tests/test_vectors.py` `TestQueryTransactions.test_feedback_round_trip_and_survives_index_rebuild`;
`runtime/tests/test_vault_querylog.py` `QueryLogIsolationTests.test_daily_log_carries_the_query_id_and_errors_are_recorded`;
`runtime/tests/test_vault_assessment_2026_11_25.py` `FeedbackTests.test_question_checks`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Disabled logging
verifies: [C3]
---

`runtime/tests/test_vault_logs.py` `TestWrite.test_logging_can_be_disabled` and `TestNeverBreaksTheCommand.test_unwritable_log_dir_leaves_exit_code_and_stdout_unchanged`
(the event log); for the query log, with `VG_LOG_ENABLED=0` a `context` run leaves the `queries` table's row
count unchanged (No automated test yet. for that check).
<!-- file: TC-3.md -->
---
id: TC-3
title: Reads, captures and reports
verifies: [C6, C7, C8]
---

`runtime/tests/test_vault_assessment_2026_11_18.py` `ImplicitFeedbackTests.test_session_is_recorded_from_claude_code_session_id`,
`test_read_after_query_is_tied_to_that_query`, `test_read_in_another_session_is_not_attributed` and
`test_explicit_query_id_attributes_without_a_session`; `runtime/tests/test_vault_assessment_2026_11_25.py`
`FeedbackTests.test_absent_and_capture_after_count_as_correct_absence`; `runtime/tests/test_vault_querylog.py`
`QueryLogIsolationTests.test_test_actor_is_recorded_but_excluded`.
<!-- file: prose.md -->
Only the agent that used a query's results can say which were useful, and only against what it was actually
trying to find out, which is why feedback asks for the question. The tables outlive the index: a rebuild, a
deleted index or a recreated database container never loses them (ADR-VAULT-4).

Migrated from R-VAULT-040 and R-VAULT-041 of the earlier specification (SRC-17). As built, ids and feedback
live in the query-log database, not in `query_feedback` lines of the daily log, and `vg serve` assigns no id.
