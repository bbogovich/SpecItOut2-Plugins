---
id: R-VAULT-008
title: Hubs, exclusions, daily logs and stale notes are left out
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 8
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
reverse_engineered: true
hash: f8103cc8884d
pins: [specification@0.7.1]
---

C1: A hub — a note of type `index` or `moc`, a note tagged `moc` or `index`, a note named `index.md` or `moc.md` (alone or after `/`, `-` or `_`), or the vault-root `tags.md`, `keywords.md` or `Projects/projects.md` — MUST NOT be returned as a match and MUST NOT be expanded through, unless it is a seed or the caller passes `--include-hubs`, `--type index|moc` or `--tag moc|index`.
C2: Skipped hubs MUST be reported in `hubs_skipped` (at most 10, the most often skipped first), with a hint that `vg neighborhood <hub> --depth 1` lists a hub's children.
C3: Notes under `exclude.folders` or carrying a tag of `exclude.tags` MUST NOT be returned or traversed by `search`, `context`, `neighborhood` or `route`, and MUST remain indexed and reachable by `read` and `node`; `--include-excluded` MUST lift this for one call.
C4: Notes of type `daily`, and notes under `dailyDir` (default `DailyNotes/`), MUST be left out of search and expansion unless `--include-daily` or `--type daily` is given.
C5: Notes with status `superseded` or `wrong` MUST be left out of matches, vector seeds, expansion and routes unless `--include-stale` or a `--status` filter is given.
C6: `--type`, `--area`, `--status` and `--tag` MUST keep only matches with exactly that type, first-level folder, status or tag.
