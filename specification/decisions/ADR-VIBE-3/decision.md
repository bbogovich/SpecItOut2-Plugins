---
id: ADR-VIBE-3
title: Document signals never stop the queue
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: decisions
order: 3
reverse_engineered: true
hash: abe5ab8f47cd
---

D1: In a prototype the code is the truth: documents are corrected to the code, and document signals (suspect citations, unstable items, untested requirements, an audit due) are amber at most, while only code signals (failing tests, large files, duplication, TODOs) can turn health red.
O1: rejected: the specification as a gate on code — it would stall rapid prototyping on bookkeeping written after the code.
C1: Red health holds back new feature issues until a refactor has run; amber never stops the queue (policy vibe-queue).
C2: Audits settle document drift in bulk (F-VIBE-6).
