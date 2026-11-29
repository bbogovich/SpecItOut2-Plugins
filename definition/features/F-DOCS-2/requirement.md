---
id: F-DOCS-2
title: Every change recorded and replayable
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 2
hash: 61a30c41657c
source: [SRC-5, SRC-15, SRC-18]
requires: [F-DOCS-1]
reverse_engineered: true
---

G1: A document edited in place loses what changed, when and why, and a reader catching up between two versions has to compare whole pages.
C1: A released item is changed only through a draft: `sio-docs draft` copies it into `<item>/.draft/`, the author edits the copy, and `sio-docs record` turns the difference into a change record `CR-<n>.md`.
C2: A change record states clause operations keyed by label (insert, edit, replace, delete, order, front-matter key) and a unified diff of every other tracked file, with the content hash it starts from and the one it ends at.
C3: The item's first recorded change also writes `base.md`, a snapshot of the whole item, so `base.md` followed by `CR-1` … `CR-n` reproduces the current files exactly.
C4: Each record has a kind — `additive` (definition tiers only), `revision`, `correction`, `clarification`, `editorial` or `retire` — and a one-line summary.
C5: A record applied to any state other than the one it was written against is refused rather than misapplied.
AC1: After `draft`, an edit and `record`, the item's folder holds `CR-<n>.md`, its `rev` is n and its `version` is `pending`.
AC2: `record` on a draft that changes nothing is refused with `the draft changes nothing`.
AC3: Editing a released item's files outside a draft makes `sio-docs check` fail, naming the item.
A1: F-DOCS-3 (a release stamps the records), F-DOCS-5 (the check replays them).
