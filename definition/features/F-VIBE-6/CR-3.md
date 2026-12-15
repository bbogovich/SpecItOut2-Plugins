---
id: F-VIBE-6.CR-3
target: F-VIBE-6
kind: revision
version: 0.6.0
date: 2026-12-15
issue: "#21"
summary: import lines are not duplicated code (#21)
from: feb0b8c29ccd
to: 19f9902a0992
---

## Clauses

@ meta.source
- [SRC-14, SRC-16, SRC-18, SRC-21, SRC-22]
+ [SRC-14, SRC-16, SRC-18, SRC-21, SRC-22, SRC-23]
@ AC8 insert after AC7
+ Two source files that share only a run of import lines give `duplicate_blocks` 0.

## Files

(none)
