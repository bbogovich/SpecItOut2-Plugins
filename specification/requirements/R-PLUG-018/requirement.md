---
id: R-PLUG-018
title: Policy markers and hooks
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 18
source: [F-PLUG-4]
constrained_by: [A-PLUG-4]
reverse_engineered: true
hash: 9bb3f1efb9a7
---

C1: The policy guard MUST record a loaded topic as an empty file `policy-sessions/<session>/<agent or main>/<topic>` under `$SPECITOUT_DATA`, else `$CLAUDE_PLUGIN_DATA`, else `~/.cache/specitout`.
C2: The post-tool hook, and `sio-policy record --bash CMD --session S [--agent A]`, MUST mark the registered topics of a completed `policy need|show` command, unless the tool response is `interrupted` or `is_error`.
C3: A session start whose source is `clear` or `compact`, by the hook or by `sio-policy start --source`, MUST delete that session's marks.
C4: The session-start hook MUST delete session mark folders not modified for seven days.
C5: When `CLAUDE_ENV_FILE` is set, the session-start hook MUST append `export SPECITOUT_PLUGIN_ROOT="<root>"` and `export PATH="<root>/bin:$PATH"` to it.
C6: In a project, the session start MUST give context ending in `Topics: <registered topics, sorted>.`; outside one it MUST give none.
C7: `policy.py hook <session-start|pre-tool|post-tool|stop>` MUST exit 0 on every path, writing an internal error to standard error only; `stop` MUST do nothing.
C8: The plugin hooks MUST run `scripts/policy.py hook` at SessionStart (timeout 15 s), at PreToolUse for `Bash|Edit|Write|MultiEdit|NotebookEdit` (10 s) and at PostToolUse for `Bash` (10 s).
