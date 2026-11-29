---
title: "Architecture: VibeItOut prototyping"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: ARCH.VIBE
---

# Architecture: VibeItOut prototyping

VibeItOut adds one Python module (A-VIBE-1) to the code it shares with SpecItOut, a shell dispatcher
(A-VIBE-2), two hooks (A-VIBE-3), the sources of its skills and agents (A-VIBE-4) and four policies
(A-VIBE-5). Its stored state is the run state (M-VIBE-1), the prototype manifest (M-VIBE-2) and the trailers
of its commits (M-VIBE-3).

```mermaid
flowchart LR
  vio["bin/vio (A-VIBE-2)"] --> vibe["scripts/vibe.py (A-VIBE-1)"]
  vio --> life["scripts/lifecycle.py (shared)"]
  vio --> issues["issue client (shared)"]
  hooks["hooks (A-VIBE-3)"] --> vibe
  skills["skills and agents (A-VIBE-4)"] --> vio
  skills --> pol["policies (A-VIBE-5)"]
  vibe --> issues
  vibe --> docs["vio-docs (shared)"]
  vibe --> life
  vibe --> git[(git: main, docs, issues)]
```

<!-- slot: elements -->

## Stored entities

<!-- slot: entities -->

## Decisions

<!-- slot: decisions -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
