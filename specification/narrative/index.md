---
title: SpecItOut Plugins Specification
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: HOME
---

# SpecItOut Plugins Specification

The requirements the plugins meet, as built. Each requirement cites the features it refines, holds one
obligation per clause (`C`), and has test cases (`TC-n`) naming the tests that verify each clause. The
architecture pages hold the modules (`A-`), stored entities (`M-`) and decisions (`ADR-`) of each area.

Under the VibeItOut workflow the code is the truth: an implementer records as-built corrections with each
issue, and audits bring the specification in line with the code in bulk.

| Area | Requirements | Architecture |
|---|---|---|
| `VAULT` | [SIO-Vault knowledge vault](vault.md) | [Architecture](architecture/vault.md) |
| `REF` | [Book references (sio-ref)](references.md) | [Architecture](architecture/references.md) |
| `ISSUE` | [Issue client](issues.md) | [Architecture](architecture/issues.md) |
| `DOCS` | [Documents tool (sio-docs)](documents.md) | [Architecture](architecture/documents.md) |
| `LIFE` | [SpecItOut lifecycle and workflows](lifecycle.md) | [Architecture](architecture/lifecycle.md) |
| `VIBE` | [VibeItOut prototyping](vibe.md) | [Architecture](architecture/vibe.md) |
| `PLUG` | [Plugin packaging and shared infrastructure](packaging.md) | [Architecture](architecture/packaging.md) |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-11-29 | Initialized |
| 0.2.0 | 2026-11-29 | First content, reverse-engineered from the code and migrated from the earlier specification and definition |
