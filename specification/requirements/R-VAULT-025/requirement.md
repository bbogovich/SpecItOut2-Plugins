---
id: R-VAULT-025
title: The curation report and the curator
status: active
version: 0.11.2
rev: 3
page: VAULT.1
slot: reqs
order: 25
source: [F-VAULT-8]
constrained_by: [A-VAULT-6, A-VAULT-7]
requires: [R-VAULT-024]
reverse_engineered: true
hash: d7ac24727555
pins: [specification@0.7.1]
---

C1: `sio-vault curation [--days N] [--limit N]` MUST read the `query` events of the daily logs in the window (default 7 days), the query-log database (for C9) and the index, and write nothing.
C2: The report MUST give the query volume and its split by command, the zero-result and any-term query counts, the approximate applicable share, the relation mix of expansions, the `relates-to` links most traversed (`retype_candidates`, per unordered note pair, ranked by distinct queries, at most `--limit`, default 15), notes that brought four or more results into one query without being labelled hubs (`hub_candidates`), the hubs skipped, notes sharing a file name (`same_name_notes`), and the zero-result and any-term queries with their query ids.
C3: Each ranked link, hub candidate and skipped hub MUST cite up to three example queries.
C4: The report MUST leave out the events of queries served by `vg serve` (`arguments.via` `"serve"`) and of actors whose name starts with `test`, unless `--include-serve` or `--include-tests` is given, and MUST report how many it left out.
C5: An unparseable log line MUST be skipped without changing the counts.
C6: The report MUST add `similar_unlinked`: up to 30 note pairs whose similarity lies in the model's similar band (snowflake-arctic-embed-m-v1.5 0.809–0.944, bge-small-en-v1.5 0.90–0.97) and that have no link either way, leaving out daily logs and excluded folders, or `available: false` with the reason when vectors are unavailable.
C7: The `vault-curator` agent MUST offer a curation pass and a read-only effectiveness analysis, MUST take its work from this report, `sio-vault doctor` and `sio-vault stats`, and MUST report contradictions, deletions and mislabelled hubs to the developer instead of resolving them.
C8: The report MUST leave out the events of actors whose name starts with `agent:compare` or `bench` (backend-comparison and benchmark runs), unless `--include-compare` is given, and MUST report how many it left out.
C9: The report MUST add `absent_not_captured`: the queries in the window whose latest report is `--absent` and that no capture in the same session followed within 120 minutes, newest first, at most `--limit`, each with its query id, text and session; and `absent_not_captured_queries`, their number before the limit. It MUST leave out the actors C4 and C8 leave out, under the same flags.
