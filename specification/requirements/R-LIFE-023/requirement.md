---
id: R-LIFE-023
title: Prototype evidence and coverage
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-9, SRC-18]
requires: [R-LIFE-022]
reverse_engineered: true
hash: 99e09b99c089
---

C1: `sio proto evidence` and `sio proto coverage` MUST refuse while `sio proto status` reports a missing repository or tag.
C2: Evidence MUST read every file with `git show <tag>:<path>` at the tags, never from the prototype's worktrees, and MUST NOT write to the prototype.
C3: Evidence MUST list, per tier (or `--tier`), every item folder (a narrative page is not an item) and every `TC-n.md`, each with its change records, corrections, as-built records (summaries starting `as built`), `reverse_engineered` and its citation `Proto:<ID>@<frozen version>`.
C4: An item MUST be unstable when it has at least `--unstable` change records (default 3) or two as-built records.
C5: Evidence MUST give the bugs per cited requirement, the commits marked `Refactor: yes`, the issues labelled `deferred`, the known gaps and health from the freeze, the test-case citations, and a note that security, scale and similar absences are the analyst's to judge.
C6: `sio proto coverage` MUST collect the `Proto:` citations in the `source` of every item of this repository's tiers, and the items whose source is `new` or whose `origin` is `new`.
C7: Coverage MUST list a citation of an item missing at the documents tag as unresolved, and one whose version is not the frozen version of the item's tier as repinned.
C8: Coverage MUST give per tier the live items, how many are carried, and those not carried (retired and removed items not counted), and `ok` only when nothing is unresolved or repinned.
