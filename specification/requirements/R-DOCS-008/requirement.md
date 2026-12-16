---
id: R-DOCS-008
title: Releasing a tier
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 8
hash: d482c557f2b8
source: [F-DOCS-3]
constrained_by: [A-DOCS-1]
requires: [R-DOCS-005]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `release --bump major|minor|patch --summary S` MUST compute the new version from the tier's newest change set (0.0.0 when it has none): `M+1.0.0`, `M.m+1.0` or `M.m.p+1`.
C2: `release` MUST replace `version: pending` with the new version in every pending change record of the tier.
C3: `release` MUST set the new version on every item of the tier at `version: pending` and change its `status` from `draft` to `active`.
C4: For an item released for the first time without change records, `release` MUST recompute its hash and, when the tier has upstream tiers and the item has no `pins`, set `pins` to the upstream tiers' current versions.
C5: For an item whose `base.md` holds its pending state and whose records are all pending, `release` MUST first delete `base.md` and the records and set `rev: 0`.
C6: `release` MUST write `changes/<version>.md` with front matter `version`, `date` (from `--date`, default today), `pages` (the sorted `page` values of the items it changed) and `issues` (from the comma-separated `--issues`, when given), followed by the summary, and write the version to `VERSION`.
C7: `release` MUST print the version, prefixed by the tier's name and a space when the project has several tiers and `--tier` was not given.
