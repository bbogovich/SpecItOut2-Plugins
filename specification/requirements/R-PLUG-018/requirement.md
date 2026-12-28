---
id: R-PLUG-018
title: Policy markers and hooks
status: active
version: 0.11.0
rev: 2
page: PLUG.1
slot: reqs
order: 18
source: [F-PLUG-4, SRC-21]
constrained_by: [A-PLUG-4]
reverse_engineered: true
hash: 315e135030fa
refs: [R-PLUG-025]
---

C1: The policy guard MUST record a loaded topic as an empty file `policy-sessions/<session>/<agent or main>/<topic>` under `$SPECITOUT_DATA`, else `$CLAUDE_PLUGIN_DATA`, else `~/.cache/specitout`.
C2: The post-tool hook, and `sio-policy record --bash CMD --session S [--agent A]`, MUST mark the registered topics of each simple command of a completed command line that is itself `policy need|show`, unless the tool response is `interrupted` or `is_error`.
C3: A session start whose source is `clear` MUST delete that session's marks, and one whose source is `compact` the marks of its main context only, by the hook or by `sio-policy start --source`.
C4: The session-start hook MUST delete session mark folders not modified for seven days.
C5: When `CLAUDE_ENV_FILE` is set, the session-start hook MUST append `export SPECITOUT_PLUGIN_ROOT="<root>"` and `export PATH="<root>/bin:$PATH"` to it.
C6: In a project, the session start MUST give context holding `Topics: <registered topics, sorted>.` and the model rule: the configured `models` overrides by agent, or that there are none, and that an agent without an override starts on its own default; outside one it MUST give none.
C7: `policy.py hook <session-start|pre-tool|post-tool|stop>` MUST exit 0 on every path, writing an internal error to standard error only; `stop` MUST do nothing. The refusals of R-PLUG-025 run in a hook of their own and are not covered by this clause.
C8: The plugin hooks MUST run `scripts/policy.py hook` at SessionStart (timeout 15 s), at PreToolUse for `Bash|Edit|Write|MultiEdit|NotebookEdit` (10 s) and at PostToolUse for `Bash` (10 s).
C9: The policy guard MUST ignore a subagent's mark older than the newest `compact_boundary` record in that subagent's transcript, `<transcript_path without .jsonl>/subagents/agent-<agent_id>.jsonl` (or `transcript_path` itself when it is that file); a missing or unreadable transcript MUST leave the marks valid.
C10: VibeItOut's own session-start line MUST NOT repeat the model rule.
