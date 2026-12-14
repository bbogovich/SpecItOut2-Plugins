---
id: R-LIFE-025.CR-1
target: R-LIFE-025
kind: revision
version: 0.5.0
date: 2026-12-14
summary: "Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21)"
from: 833e63048353
to: 08561f27a2d2
---

## Clauses

@ meta.source
- [F-LIFE-10]
+ [F-LIFE-10, SRC-21]
@ C5 edit
~ The check MUST cover: `bin/sio`, `bin/sio-docs` and `bin/sio-policy` running; SIO-Vault installed and `sio-vault stats` working; the host's plugin or extension installed and enabled for the project; {+for Qwen Code and OpenCode +}the managed context block present and equal to `templates/global-claude-md.md` in the host's instructions file; and `sio-policy audit`.
@ C7 edit
~ `--repair` MUST replace a missing or stale `~/.local/bin` entry with that wrapper {+and, for Qwen Code +}and{+ OpenCode,+} add a missing context block, and MUST NOT overwrite a context block that differs.

## Files

(none)
