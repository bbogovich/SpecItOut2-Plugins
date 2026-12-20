---
requirement: R-LIFE-029
title: A new design tier names its mockup pack
status: implemented
version: 0.10.2
date: 2026-12-20
issue: 30
---

# R-LIFE-029 — A new design tier names its mockup pack

<!-- written by `vio-docs ledger record`; never edit -->

| Version | Date | Status | Issue | Change in the code | Pages |
|---|---|---|---|---|---|
| 0.10.2 | 2026-12-20 | implemented | #30 | mockup_pack and tier_config write the design tier's pack in docs.json (sio init, vio init; --mockup-pack refused without a created design tier or for a bad id); publish_pages.sh mockitdown_hint; sdd-init and vibe-init pass --mockup-pack; the Pages workflow sets no mockitdown variable | [SpecItOut lifecycle and workflows](../narrative/architecture/lifecycle.md), [VibeItOut prototyping](../narrative/architecture/vibe.md) |
