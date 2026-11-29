---
id: TC-2
title: Pruning, environment and failure safety
verifies: [C4, C5, C7, C8]
---

Check: a mark folder with a modification time eight days old is gone after a session start; with
`CLAUDE_ENV_FILE` set, the file gains the two export lines; `echo 'not json' | policy.py hook pre-tool` exits 0
with a message on standard error; `shared/hooks/hooks.json` lists the three events with those matchers and
timeouts. No automated test yet.
