---
id: F-DOCS-8
title: Renaming and promoting items
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 8
hash: e4e21512644a
source: [SRC-5]
reverse_engineered: true
---

G1: Items created without an area code, or scoped inside another item, later need a new ID or a new place without breaking any citation.
C1: `sio-docs rename OLD NEW` gives an item a new ID of the same kind, keeping OLD as an alias that still resolves for other tiers and raises no suspect.
C2: A rename rewrites the tier's front-matter citations of OLD through editorial change records, and lists the text mentions of OLD for review (or rewrites them with `--text`).
C3: `sio-docs promote` moves a scoped item to its collection's global folder through a recorded change.
AC1: After `sio-docs rename F-1 F-GEN-1`, `F-GEN-1` has `aliases: [F-1]`, a feature that required `F-1` requires `F-GEN-1`, and the design's `F-1` citations pass `check`.
AC2: A rename to an area code not in `areas.md` is refused.
