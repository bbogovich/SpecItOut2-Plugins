---
id: R-LIFE-025
title: Host files and setup check
status: active
version: 0.5.0
rev: 1
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-10, SRC-21]
reverse_engineered: true
hash: 08561f27a2d2
---

C1: `SpecItOut/hosts/claude-code/project-settings.json` MUST enable `specitout@specitout-plugins` for one project.
C2: `SpecItOut/hosts/qwen/settings.json` MUST register the session-start, pre-tool (`Bash|Edit|Write`) and post-tool (`Bash`) hooks as `policy.py hook session-start|pre-tool|post-tool`, and set `SPECITOUT_PLUGIN_ROOT` and `SPECITOUT_DATA`.
C3: The OpenCode adapter `SpecItOut/hosts/opencode/specitout/server.ts` MUST relay every decision to `scripts/policy.py`, MUST reject a call when the guard exits 3, and MUST allow the call on any other error.
C4: `check_setup.sh [--repair] [--host claude|qwen|opencode] [project]` MUST print only problems, one `FAIL` line each with the command that fixes it, then `specitout setup (<host>): OK` or `<n> problem(s)`, and exit non-zero on any problem; an unknown host MUST exit 2.
C5: The check MUST cover: `bin/sio`, `bin/sio-docs` and `bin/sio-policy` running; SIO-Vault installed and `sio-vault stats` working; the host's plugin or extension installed and enabled for the project; for Qwen Code and OpenCode the managed context block present and equal to `templates/global-claude-md.md` in the host's instructions file; and `sio-policy audit`.
C6: For Qwen Code and OpenCode, `sio`, `sio-docs`, `sio-policy` and `sio-cost` MUST be on the PATH, and on every host any `~/.local/bin` entry with those names MUST be a wrapper that runs `scripts/route.sh <command>`; any other entry MUST be reported as stale.
C7: `--repair` MUST replace a missing or stale `~/.local/bin` entry with that wrapper and, for Qwen Code and OpenCode, add a missing context block, and MUST NOT overwrite a context block that differs.
