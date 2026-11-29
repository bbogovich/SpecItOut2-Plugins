---
id: ADR-VIBE-4
title: Graduation freezes and rebuilds by analysis
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: decisions
order: 4
reverse_engineered: true
hash: 6810a50df638
---

D1: Graduation freezes the prototype at tags and creates fresh SpecItOut repositories that reference it as `Proto`, instead of promoting its documents.
O1: rejected: promoting the prototype's documents into production items — they describe the prototype's shortcuts as requirements.
C1: A frozen prototype is read-only: no play, no commit, no edits (R-VIBE-018, R-VIBE-021).
C2: The production project cites prototype items as `Proto:ID@version` and starts from sources, not items (R-VIBE-019).
C3: Known gaps accepted at freeze travel to the new project's manifest.
