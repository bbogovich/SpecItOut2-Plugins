---
id: R-LIFE-021
title: Global configuration
status: active
version: 0.3.0
rev: 1
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-8, SRC-9, SRC-19]
reverse_engineered: true
hash: b136526c83bb
---

C1: `sio config` MUST read and write `~/.claude/specitout.json`, and MUST refuse a file that is not valid JSON.
C2: `sio config show` MUST print `file`, `exists`, `vault`, `delegation` (each delegation function's setting), `models`, `pricing` (model names) and `harnesses` (names).
C3: `sio config check` MUST report a `vault` that is not a directory, an unknown delegation function, a delegation that is not `{harness: claude|qwen|opencode, model}` or null, a `models` entry naming no agent or a model other than `opus`, `sonnet`, `haiku` or `fable` (the aliases the Agent tool takes), a price whose `input`, `output`, `cache_read` or `cache_write` is not a number, and a missing or different managed context block in `~/.claude/CLAUDE.md`.
C4: `sio config set KEY VALUE` MUST accept only the top-level keys `vault`, `db`, `delegation`, `models`, `pricing`, `harnesses`, `readOnlyPrefixes` and `exclude`, MUST refuse an unknown delegation function or agent and a `models` value that is neither null nor one of C3's aliases, and MUST parse VALUE as JSON, else take it as a string.
C5: `sio config set` MUST be a dry run printing `before` and `after` unless `--apply` is given.
