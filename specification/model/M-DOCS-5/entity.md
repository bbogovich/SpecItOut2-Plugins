---
id: M-DOCS-5
title: Ledger record
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: entities
order: 5
hash: d473242f24ce
reverse_engineered: true
---

F1: requirement: string · key — the requirement's ID; the file is `<dir>/<R-ID>.md`
F2: title: string — the requirement's title
F3: status: enum — `in-progress`, `implemented`, `partial` or `removed`
F4: version: string — the requirement version processed
F5: date: date — of the latest entry
F6: issue: string — of the latest entry, when given
F7: history: table — `Version | Date | Status | Issue | Change in the code | Pages`, newest first
I1: A ledger record MUST be written only by `ledger record`.
