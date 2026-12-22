---
id: R-VAULT-010
title: Handoff questions, brief answers and alternative phrasings
status: active
version: 0.10.9
rev: 4
page: VAULT.1
slot: reqs
order: 10
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
requires: [R-VAULT-009]
reverse_engineered: true
hash: 74e69883802d
pins: [specification@0.7.1]
---

C1: A query that names a handoff (`handoff`, `re-entry`, `left off`, `leave off`, `last session`, `previous session`, `where did we`, `where were we`, `pick up where`) MUST, in `search` and in a hybrid `context`, match its subject (the query without its handoff words, plus the `--project` ids) against every note including daily logs, and return the matches newest first: those updated in the last 45 days before older ones, and within a day the daily log first.
C2: Such an answer MUST carry `recency` (the subject and the order) and, in `context`, `retrieval.mode` `recency`.
C3: `context --brief` (or `VG_BRIEF=1`, or `contextFormat: "brief"` in the configuration) MUST print only `queryId`, `query`, `retrieval` (mode, best similarity, weak match), the answer's `scope` and `warning` when it has them, `matches` (path, title, type, a status other than active, confidence, section, similarity, and a summary of at most 220 characters unless it restates the title), `linked` (path, title, `via` as `<relation> from <note>`, a summary of at most 140 characters), `hubs_skipped`, `hint` and `next`.
C4: The query log MUST record the full context answer whether or not `--brief` shaped what was printed.
C5: `context --also "A | B"` MUST seed from the question and up to three alternative phrasings, fused by reciprocal rank, and MUST report the answer as weak only when every phrasing is weak.
C6: `--entity-links` (or `VG_ENTITY=1`, or `entityLinking` in the configuration) MUST add to the fusion, as a third list, the notes whose short title (at most four words, at least two of them content words of six or more letters in all) the query contains word for word.
C7: A query asking for the latest result (`latest`, `newest`, `most recent`, `current`) MUST, in `search` and in a hybrid `context`, break near-ties between notes of the same type by their `updated` date, newest first, and MUST say so in `recency`: walking down the ranking, notes scoring within 10% of the first of a run (in `context`, of the fused score, within one fusion tier and before the seeds are cut) are a near-tie, and the places notes of one type hold in it are refilled with them newest first.
C8: A handoff answer scoped with `--project` MUST list only the daily logs that mention the project's id, name or an alias.
