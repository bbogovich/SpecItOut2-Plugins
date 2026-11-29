---
id: A-ISSUE-1
title: Issue command line
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: elements
hash: c2ffc6300f4d
realizes: [F-ISSUE-2]
level: module
order: 1
reverse_engineered: true
---

P1: provides: the `sio` command groups `issues`, `notes` and `config` (`runtime/specitout/sio.py`: `build_parser`, `run`, `main`)
P2: provides: the output contract of R-ISSUE-003 — one JSON document on standard output, exit codes 0, 1 and 2
U1: uses A-ISSUE-2 — every `issues` and `notes` command is one call to an issue operation
U2: uses A-ISSUE-10 — `issues forge` and `issues migrate`
K1: The issue command line MUST contain no issue rule of its own; it parses arguments and maps them onto issue operations.
K2: The issue command line MUST read defaults for `--actor` and `--run` from `SPECITOUT_ACTOR` and `SPECITOUT_RUN`.
