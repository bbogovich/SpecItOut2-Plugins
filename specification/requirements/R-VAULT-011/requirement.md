---
id: R-VAULT-011
title: Paths and routes between notes
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 11
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
requires: [R-VAULT-009]
reverse_engineered: true
hash: 2ecce364bafb
pins: [specification@0.7.1]
---

C1: `sio-vault path <src> <dst>` MUST return the fewest-hop link path between two notes, following links in both directions, up to `--depth` hops (default 6), as `{src, dst, hops, path, steps}`, or the error `No link path within <n> hops`.
C2: `sio-vault route "<from>" "<to>"`, an experimental command, MUST take its ends from two searches (up to `--seeds`, default 5, each), scoped by `--from-keyword` and `--to-keyword`, else `--keyword`, and MUST report a note matching both in `in_both` without routing to it.
C3: `route` MUST find the strongest paths, strength being the product of `weight × hop decay` along the path with `relates-to` capped at 0.5, by a shortest-path search on `−ln(weight × hop decay)` from all sources at once, up to `--depth` hops (default 4), returning at most `--limit` routes (default 3), each ending at the first target it reaches.
C4: `route` MUST NOT traverse hubs, excluded notes, daily notes or, without `--include-stale`, stale notes; it MUST apply no keyword scope between the ends other than `--via-keyword`, and MUST honour `--rel`.
C5: Every link touching an intermediate note MUST weigh at least `--min-link` (default 0.6), a direct source-to-target link being exempt, and a path whose strength falls below `--min-strength` (default 0.02) MUST be pruned during the search.
C6: `route` MUST output each route as `{strength, hops, path, rels}`, with every title once in `titles` and the intermediate notes in `bridges`; with no route it MUST hint that the areas may be unconnected, and when one end matched nothing, that the query or its keyword should be widened.
