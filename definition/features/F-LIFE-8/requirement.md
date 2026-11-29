---
id: F-LIFE-8
title: Coverage, queue plan and global configuration
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-15, SRC-9]
reverse_engineered: true
hash: f0410fd2f298
---

G1: The developer needs to see what is tested and implemented, what to work on next, and to configure delegation and pricing, without reading files.
C1: The developer lists, per requirement, its clauses, tested clauses, test cases, ledger status, change count and token cost (`sio coverage`).
C2: The developer sees the open issues in dependency waves with the next ones to start (`sio plan`).
C3: The developer shows, checks and sets the global configuration `~/.claude/specitout.json` (`sio config`), as a dry run until `--apply`.
AC1: `sio coverage --gaps` lists clauses no test case verifies and requirements with no test case.
AC2: `sio plan` puts an issue in a later wave than every open issue it depends on.
AC3: `sio config set` without `--apply` leaves the file unchanged.
