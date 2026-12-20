---
requirement: R-ISSUE-032
title: Ready and the queue refuse screens without a mockup
status: implemented
version: 0.10.1
date: 2026-12-20
issue: 29
---

# R-ISSUE-032 — Ready and the queue refuse screens without a mockup

<!-- written by `vio-docs ledger record`; never edit -->

| Version | Date | Status | Issue | Change in the code | Pages |
|---|---|---|---|---|---|
| 0.10.1 | 2026-12-20 | implemented | #29 | as built (#29): the gate is design_gate.py (DesignGate, check_ready, refuse); create, label and enqueue ask it; the runner's own moves, a ready issue and planned entries are not refused; an unreadable design tier is design_gate: unavailable | [Issue client](../narrative/architecture/issues.md) |
| 0.8.0 | 2026-12-20 | implemented | #29 | design_gate.py: DesignGate, check_ready, refuse; create, label and enqueue ask it; refuses nothing without a named pack or when the documents cannot be read (design_gate: unavailable); the runner's own moves are not gated | [Issue client](../narrative/architecture/issues.md) |
