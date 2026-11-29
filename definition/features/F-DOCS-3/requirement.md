---
id: F-DOCS-3
title: Versioned tier releases
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 3
hash: 8fe1d8748d16
source: [SRC-5, SRC-18]
requires: [F-DOCS-2]
reverse_engineered: true
---

G1: Readers and downstream projects need one version per tier that says exactly which changes it contains.
C1: `sio-docs release --bump major|minor|patch --summary "…"` stamps every pending change record and new item of a tier with the next version, writes a change set `changes/<version>.md` and updates the tier's `VERSION`.
C2: A release activates the items it releases for the first time (`draft` → `active`).
C3: A new item has no history until its first release: change records made while it was pending are dropped by that release, so it is new at that version.
C4: With several tiers, a release names its tier (`--tier`), releases each tier with pending content (`--pending`), or takes the only tier with pending content; it never guesses between several.
C5: `sio-docs collapse` repairs an item that an older tool released with its pending records.
AC1: Releasing a new item recorded while pending leaves no `base.md` or `CR-*.md`, the item `active` at `rev: 0`, and `sio-docs check` passing.
AC2: A release with pending content in two tiers and neither `--tier` nor `--pending` is refused.
AC3: `collapse` refuses an item whose history began after its first release.
