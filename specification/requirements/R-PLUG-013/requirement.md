---
id: R-PLUG-013
title: Setup check and the global context block
status: active
version: 0.5.0
rev: 1
page: PLUG.1
slot: reqs
order: 13
source: [F-PLUG-3, SRC-21]
constrained_by: [A-PLUG-3]
requires: [R-PLUG-012]
reverse_engineered: true
hash: b9e3eb49a7f8
---

C1: `scripts/check_setup.sh [--repair] [--host claude|qwen|opencode] [project-dir]` MUST report each problem as one line `  FAIL <problem>: <fix>`, MUST NOT start a model session, and MUST exit 2 for an unknown host.
C2: The setup check MUST report when `bin/sio --help`, `bin/sio-docs --help` or `bin/sio-policy list` fails, when `sio-vault` is not on the PATH, and when `sio-vault stats` fails.
C3: For each of `sio`, `sio-docs`, `sio-policy` and `sio-cost`, the setup check MUST report a `~/.local/bin` entry that is not exactly the wrapper running `scripts/route.sh <command>` as stale, and on hosts other than `claude` a command missing from the PATH.
C4: Only with `--repair`, the setup check MUST replace each reported entry with that wrapper, mode 755, and print `repaired: ~/.local/bin/<command> now runs scripts/route.sh <command>`.
C5: For host `claude` the setup check MUST report a missing plugin (no `"specitout` in `claude plugin list --json`) and, in a project with `.specitout/sdd.json`, a plugin not enabled in `.claude/settings.json` or `.claude/settings.local.json`; for `opencode`, a failing `sio-vault-opencode --check` or `sio-opencode --project <dir> --check`.
C6: For hosts other than `claude`, whose vault rules SIO-Vault's session start gives, the block between `<!-- specitout:vault-policy:begin -->` and `<!-- specitout:vault-policy:end -->` in the host's global file (`~/.qwen/QWEN.md` or `~/.config/opencode/AGENTS.md`) MUST equal `templates/global-claude-md.md`: a missing block MUST be reported, and appended only with `--repair`; a differing block MUST be reported and never rewritten.
C7: The setup check MUST run the policy audit, print `specitout setup (<host>): OK` or `specitout setup (<host>): <n> problem(s)`, and exit non-zero when it found a problem.
