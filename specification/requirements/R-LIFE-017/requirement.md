---
id: R-LIFE-017
title: Corrections in the layer at fault
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-7, SRC-18]
reverse_engineered: true
hash: d2d4a0ac2215
---

C1: `sio correct file BUG --layer L --title T --body B` MUST require all four, with `--layer` one of `specification`, `architecture`, `design` or `definition`.
C2: The correction MUST be filed in the project up the chain (tiers and upstream) that holds the layer's tier: the specification for `specification` and `architecture`, the design for `design` (the definition when there is no design tier), the definition for `definition`.
C3: The command MUST label the bug `spec-gap` before filing anything, so the issue client's refusal (no spec references, no analysis comment) stops it.
C4: The correction MUST be of type `correction`, or `architecture` for that layer (falling back to `correction` when the client refuses that type), with a body naming the layer at fault and the bug, and a `filed-from:<project>#<bug>` link.
C5: The bug MUST gain a dependency on `<project>#<correction>` and a comment that the fix may start once the correction is approved.
C6: `sio correct status` MUST list each open `spec-gap` bug with its upstream corrections, `may_start` (every correction approved, applied or closed) and `verifiable` (every correction applied or closed).
C7: With `--release`, every bug that may start MUST be labelled `diagnosed` and commented with the corrections' state.
