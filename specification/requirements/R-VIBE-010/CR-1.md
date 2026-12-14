---
id: R-VIBE-010.CR-1
target: R-VIBE-010
kind: revision
version: 0.3.0
date: 2026-12-14
summary: vio commit with one side named commits only that side (SRC-20)
from: b1496675df19
to: 6c76bcbca684
---

## Clauses

@ meta.source
- [F-VIBE-5]
+ [F-VIBE-5, SRC-20]
@ C5 edit
~ `vio commit` MUST be refused when code [-changed-]{+is selected+} and no document [-did,-]{+is,+} unless `--no-doc-change REASON` is given ("code changed but no document did [-…").-]{+…"); when `--code` is given without `--docs`, the message MUST say to name the documents with `--docs`.+}

## Files

(none)
