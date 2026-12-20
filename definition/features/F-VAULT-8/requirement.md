---
id: F-VAULT-8
title: Retrieval measured from real use
status: active
version: 0.9.0
rev: 1
page: FEAT.VAULT
slot: features
order: 8
source: [SRC-13, SRC-17, SRC-18]
reverse_engineered: true
hash: 28dc6a3ae9ea
---

G1: Retrieval changes must be judged by what agents actually needed, and the logs must show where the graph leads queries astray.
C1: Every query prints a `queryId`; `sio-vault feedback <queryId> --question … --useful <note> | --none | --absent` records which results the agent relied on.
C2: Opening a returned note with `read` is recorded against the query that returned it, as weaker evidence.
C3: Each query and capture is appended to a daily event log and, when the app is running, published to it, without ever delaying or failing the command.
C4: `sio-vault curation` turns the logs into curator work: the busiest `relates-to` links, notes that behave like hubs, skipped hubs, zero-result and any-term queries, same-name notes and similar notes that are not linked.
C5: `sio-vault proposals` keeps a ledger of retrieval-improvement proposals in which repeated findings aggregate.
C6: The evaluation harness in `runtime/eval/` measures a retrieval change on a generated question set before it is adopted.
AC1: `sio-vault feedback <id> --useful <a note the query did not return>` exits 2.
AC2: Feedback survives deleting and rebuilding the index.
AC3: With the log directory unwritable, a query exits 0 with unchanged output.
C7: A frozen set of real queries, labelled by their feedback, is replayed to judge every ranking change.
AC4: Two replays of the baseline set on an unchanged index report the same top-1 useful, recall@3 and weak-flag precision and recall.
