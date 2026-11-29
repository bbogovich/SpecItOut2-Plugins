---
id: R-LIFE-018
title: Release readiness and release record
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-7, SRC-18]
reverse_engineered: true
hash: 1e191b948d48
---

C1: `sio release check [--since TAG] [--severity S]` MUST report the commits since `--since`, else the latest `v*` tag, with the issues each cites.
C2: The candidate MUST hold the accepted, undelivered work items, the cited bugs that are closed or `verified`, the commit count, every project version up the chain and the pin.
C3: The readiness report MUST hold the checks: no pending items in an unaccepted set; every work item accepted; no open bug at or above `--severity` (default `high`); pins consistent along the chain; the implementation site committed and pushed; no outdated or in-progress requirement in the ledger; and `ok` only when all pass.
C4: `sio release record VERSION --notes-file F --go-by G` MUST require all three, and MUST refuse a `--go-by` that is not `human:<alias>` unless the manifest's `review.release` is `auto`.
C5: The record MUST be refused when readiness fails without `--override <reason>`, and when `releases/v<VERSION>.md` exists.
C6: The record MUST be written to `releases/v<VERSION>.md` on the implementation site with front matter `version`, `date`, `go`, `versions`, `since` and any `override`, then the notes, the work items, the fixes and the readiness table as it stood at the go.
C7: The command MUST regenerate `releases/index.md` newest first and mark every accepted set `delivered` with the version.
C8: With `--tag`, it MUST create the annotated tag `v<VERSION>`.
