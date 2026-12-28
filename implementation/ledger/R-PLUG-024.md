---
requirement: R-PLUG-024
title: "OpenCode adapter: edits and patches reach the guard"
status: implemented
version: 0.11.3
date: 2026-12-28
issue: 45
---

# R-PLUG-024 — OpenCode adapter: edits and patches reach the guard

<!-- written by `vio-docs ledger record`; never edit -->

| Version | Date | Status | Issue | Change in the code | Pages |
|---|---|---|---|---|---|
| 0.11.3 | 2026-12-28 | implemented | #45 | The OpenCode adapter reads path or filePath and every file header of patchText, resolves them against the session's folder, passes each to the guard, and refuses an edit in a project that names no file; its test loads the shipped server.ts | [Plugin packaging and shared infrastructure](../narrative/architecture/packaging.md) |
