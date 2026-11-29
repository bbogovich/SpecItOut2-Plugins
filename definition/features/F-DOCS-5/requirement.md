---
id: F-DOCS-5
title: An integrity check on every tier
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 5
hash: 0459249a13c9
source: [SRC-5, SRC-18]
requires: [F-DOCS-2]
reverse_engineered: true
---

G1: Nobody approves a prototype's documents, so the format must be checked mechanically before anything is committed.
C1: `sio-docs check` replays each item's history and compares it with the current files.
C2: It fails on an item changed without a change record, a citation that does not resolve, a prerequisite that is a clause, the item itself, retired or part of a cycle, an item placed on a missing page or slot, a page missing from the navigation, and generated pages that differ from their source.
C3: It reports every problem with its tier and the item it concerns, and exits non-zero when there is any.
AC1: `sio-docs check` exits 0 and prints `<tier>: OK` for each clean tier.
AC2: A cycle of prerequisites is reported as `requires cycle: <A> → <B> → <A>`.
AC3: A hand-edited file under `docs/` is reported as differing from the source.
