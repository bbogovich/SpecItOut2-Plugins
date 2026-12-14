---
requirement: R-PLUG-022
title: Recording and reporting token cost
status: implemented
version: 0.4.0
date: 2026-12-14
issue: 5
---

# R-PLUG-022 — Recording and reporting token cost

<!-- written by `vio-docs ledger record`; never edit -->

| Version | Date | Status | Issue | Change in the code | Pages |
|---|---|---|---|---|---|
| 0.4.0 | 2026-12-14 | implemented | #5 | A record inside Claude Code waits up to ten seconds for its own command line (same --issue and --dry-run), else exits 1; marks and records count only at the start of a simple command (C5 revised, C16); tests/test_cost.py TC-4 | [Plugin packaging and shared infrastructure](../narrative/architecture/packaging.md) |
| 0.3.1 | 2026-12-14 | implemented | #2 | Records made inside subagents cover each agent's own events once (C5, C6, C10-C15); agent field and report --by agent; CLAUDE_CODE_SESSION_ID preferred (C2, as built); tests/test_cost.py | [Plugin packaging and shared infrastructure](../narrative/architecture/packaging.md) |
| 0.2.0 | 2026-11-29 | implemented |  | Built before the specification was written; recorded at the specification's first release (as built) | [Plugin packaging and shared infrastructure](../narrative/architecture/packaging.md) |
