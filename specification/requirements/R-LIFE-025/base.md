---
id: R-LIFE-025
title: Host files and setup check
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-10]
reverse_engineered: true
hash: 833e63048353
---

C1: `SpecItOut/hosts/claude-code/project-settings.json` MUST enable `specitout@specitout-plugins` for one project.
C2: `SpecItOut/hosts/qwen/settings.json` MUST register the session-start, pre-tool (`Bash|Edit|Write`) and post-tool (`Bash`) hooks as `policy.py hook session-start|pre-tool|post-tool`, and set `SPECITOUT_PLUGIN_ROOT` and `SPECITOUT_DATA`.
C3: The OpenCode adapter `SpecItOut/hosts/opencode/specitout/server.ts` MUST relay every decision to `scripts/policy.py`, MUST reject a call when the guard exits 3, and MUST allow the call on any other error.
C4: `check_setup.sh [--repair] [--host claude|qwen|opencode] [project]` MUST print only problems, one `FAIL` line each with the command that fixes it, then `specitout setup (<host>): OK` or `<n> problem(s)`, and exit non-zero on any problem; an unknown host MUST exit 2.
C5: The check MUST cover: `bin/sio`, `bin/sio-docs` and `bin/sio-policy` running; SIO-Vault installed and `sio-vault stats` working; the host's plugin or extension installed and enabled for the project; the managed context block present and equal to `templates/global-claude-md.md` in the host's instructions file; and `sio-policy audit`.
C6: For Qwen Code and OpenCode, `sio`, `sio-docs`, `sio-policy` and `sio-cost` MUST be on the PATH, and on every host any `~/.local/bin` entry with those names MUST be a wrapper that runs `scripts/route.sh <command>`; any other entry MUST be reported as stale.
C7: `--repair` MUST replace a missing or stale `~/.local/bin` entry with that wrapper and add a missing context block, and MUST NOT overwrite a context block that differs.
<!-- file: TC-1.md -->
---
id: TC-1
title: Setup check
verifies: [C4, C6, C7]
---

`SpecItOut/tests/test_launchers.py`: `a stale symlink is reported`, `~/.local/bin/<cmd> is a route.sh wrapper` and `after repair no
~/.local/bin entry is reported`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Host files
verifies: [C1, C2, C3, C5]
---

No automated test yet. Read the three host files; on OpenCode, `sio-opencode --project <dir> --check` reports the
adapter installed, and a guarded call is rejected with the guard's reason.
<!-- file: prose.md -->
Claude Code loads the plugin as one unit; the other hosts read its parts from separate places, so the host files
say what each needs.
