---
id: ADR-LIFE-2
title: The platform scaffolder runs first, the template overlays it
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: decisions
order: 999
reverse_engineered: true
hash: 2fac05bb88af
---

D1: Where a platform has its own scaffolder (`dotnet new`, `cargo`, `npm`, `gradle`), init runs it first, removes its placeholders, lays the template's files over the result and runs the template's `post` commands.
O1: rejected: templates that copy a whole generated project — they go stale with each toolchain release.
C1: A machine without the tool still gets the template's files; the missing command is reported to run later.
C2: The scaffolder's `.gitignore` and `CLAUDE.md` are merged, not replaced.
