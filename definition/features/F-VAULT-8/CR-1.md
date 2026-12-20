---
id: F-VAULT-8.CR-1
target: F-VAULT-8
kind: revision
version: 0.9.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 355c7ce83492
to: 28dc6a3ae9ea
---

## Clauses

@ C7 insert after AC3
+ A frozen set of real queries, labelled by their feedback, is replayed to judge every ranking change.
@ AC4 insert after C7
+ Two replays of the baseline set on an unchanged index report the same top-1 useful, recall@3 and weak-flag precision and recall.

## Files

(none)
