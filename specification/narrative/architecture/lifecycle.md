---
title: "Architecture: SpecItOut lifecycle and workflows"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: ARCH.LIFE
---

# Architecture: SpecItOut lifecycle and workflows

Seven modules carry the lifecycle: the lifecycle CLI (A-LIFE-1), the template engine and catalogue (A-LIFE-2),
the stage steps (A-LIFE-3), the prototype reader (A-LIFE-4), the skill and agent sources (A-LIFE-5), host
integration and routing (A-LIFE-6) and the pages publisher (A-LIFE-7). They share one way of working: standard
library scripts printing JSON (ADR-LIFE-1), with every document change made through `sio-docs` and every issue
change through the issue client.

```mermaid
flowchart LR
  skills[Skills and agents A-LIFE-5] --> sio[bin/sio A-LIFE-6]
  sio --> life[lifecycle.py A-LIFE-1]
  sio --> stages[stages.py A-LIFE-3]
  sio --> proto[promote.py A-LIFE-4]
  sio --> tmpl[templates.py A-LIFE-2]
  life --> tmpl
  stages --> life
  proto --> life
  life --> docs[(sio-docs)]
  life --> issues[(issue client)]
  stages --> issues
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
