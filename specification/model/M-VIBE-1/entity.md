---
id: M-VIBE-1
title: Run state (.specitout/run.json)
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: entities
order: 1
reverse_engineered: true
hash: 7c12b20a291b
---

F1: state: string · required — the run state (E1–E4)
F2: run: string — the run id `vibe-<YYYYmmdd-HHMMSS>`, kept across an interruption
F3: since: ISO 8601 time — when the state last changed
F4: history: list of {at, from, to} — the last 20 transitions
F5: last_audit: {at, head, status} — written by `vio health --mark-audit`
F6: frozen: {tag, docs_tag, issues_tag?, at, definition, design?, specification, known_gaps, health} — written by `vio graduate --freeze --apply`
E1: stopped — nothing runs
E2: playing — the queue runs
E3: pausing — the current issue finishes, then the run stops
E4: interrupted — stopped while an issue was held; the next play resumes it
I1: The file `.specitout/run.json` MUST be untracked: listed in main's `.gitignore` and never staged by `vio commit`.
I2: A missing or unreadable file MUST read as `{"state": "stopped"}`.
I3: While `frozen` is set, the state MUST NOT become `playing`.
