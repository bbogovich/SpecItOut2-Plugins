---
id: R-VAULT-009
title: Graph expansion and the context answer
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 9
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
requires: [R-VAULT-007, R-VAULT-008]
reverse_engineered: true
hash: 514f7df2d8c9
pins: [specification@0.7.1]
---

C1: Graph expansion MUST visit notes best-first from the seeds (relevance 1), giving a neighbour reached over an edge the relevance `parent × weight × hop decay` (default 0.6, `--hop-decay`), and keeping for each note its best relevance, its depth and the link that gave it (`via`).
C2: Expansion over a `relates-to` edge MUST use `min(weight, 0.5)`, whatever weight is stored, and MUST NOT rewrite the stored weight.
C3: Expansion MUST follow links in both directions (`--direction in|out` keeps one), reading an incoming link as its inverse relation, and MUST drop a neighbour below the minimum relevance (0.12 for `neighborhood`, 0.15 for `context`; `--min-relevance`).
C4: `--rel <relation|group>[,…]` MUST keep only edges of those relations or groups, an unknown name being the error `Unknown rel or rel-group: "<name>"`; `--typed-only` MUST keep only links written in front matter.
C5: `sio-vault neighborhood <note…>` MUST default to depth 2 and limit 40, order its nodes by relevance and then path, and return only the edges between returned notes; seeds that resolve to no note MUST be the error `No seed note resolved`.
C6: `--skip <paths>` MUST walk through the skipped notes as usual but not return them, and the limit MUST count only the other notes.
C7: `sio-vault context "<question>"` MUST seed from the top 3 matches (`--seeds`, `VG_CONTEXT_SEEDS`) and expand them to depth 1 with a limit of 10 nodes (`--depth`, `--limit`).
C8: The context answer MUST hold `queryId`, `query`, `match_mode`, `retrieval`, `matches`, `graph` (`node_count`, `nodes`, `edges`), `hint` and `next`, the ready second-round command `vg neighborhood <relevant paths> [--keyword …] --depth 1 --limit 10 --skip <every returned path>`.
C9: A context query that matches nothing MUST return empty `seeds`, `nodes` and `edges` with a hint, not an error.
