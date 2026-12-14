---
id: R-PLUG-013
title: Setup check and the global context block
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 13
source: [F-PLUG-3]
constrained_by: [A-PLUG-3]
requires: [R-PLUG-012]
reverse_engineered: true
hash: fdbddacca6cc
---

C1: `scripts/check_setup.sh [--repair] [--host claude|qwen|opencode] [project-dir]` MUST report each problem as one line `  FAIL <problem>: <fix>`, MUST NOT start a model session, and MUST exit 2 for an unknown host.
C2: The setup check MUST report when `bin/sio --help`, `bin/sio-docs --help` or `bin/sio-policy list` fails, when `sio-vault` is not on the PATH, and when `sio-vault stats` fails.
C3: For each of `sio`, `sio-docs`, `sio-policy` and `sio-cost`, the setup check MUST report a `~/.local/bin` entry that is not exactly the wrapper running `scripts/route.sh <command>` as stale, and on hosts other than `claude` a command missing from the PATH.
C4: Only with `--repair`, the setup check MUST replace each reported entry with that wrapper, mode 755, and print `repaired: ~/.local/bin/<command> now runs scripts/route.sh <command>`.
C5: For host `claude` the setup check MUST report a missing plugin (no `"specitout` in `claude plugin list --json`) and, in a project with `.specitout/sdd.json`, a plugin not enabled in `.claude/settings.json` or `.claude/settings.local.json`; for `opencode`, a failing `sio-vault-opencode --check` or `sio-opencode --project <dir> --check`.
C6: The block between `<!-- specitout:vault-policy:begin -->` and `<!-- specitout:vault-policy:end -->` in the host's global file (`~/.claude/CLAUDE.md`, `~/.qwen/QWEN.md` or `~/.config/opencode/AGENTS.md`) MUST equal `templates/global-claude-md.md`: a missing block MUST be reported, and appended only with `--repair`; a differing block MUST be reported and never rewritten.
C7: The setup check MUST run the policy audit, print `specitout setup (<host>): OK` or `specitout setup (<host>): <n> problem(s)`, and exit non-zero when it found a problem.
<!-- file: TC-1.md -->
---
id: TC-1
title: PATH wrappers
verifies: [C1, C3, C4]
---

`SpecItOut/tests/test_launchers.py`, part 3: "a stale symlink is reported", "~/.local/bin/<cmd> is a route.sh
wrapper" (after `--repair`), "after repair no ~/.local/bin entry is reported", "a written wrapper runs
VibeItOut's vio-policy in a prototype".
<!-- file: TC-2.md -->
---
id: TC-2
title: Context block and host checks
verifies: [C2, C5, C6, C7]
---

Check with `HOME` pointed at a scratch folder: without `~/.claude/CLAUDE.md` the check reports "context block
missing"; `--repair` appends the template; editing one line inside the block makes the next run report that
it differs and leaves the file byte-identical even with `--repair`; the last line is `specitout setup
(claude): <n> problem(s)` and the exit status non-zero. No automated test yet.
<!-- file: prose.md -->
What a plugin cannot carry (PATH entries for hosts that do not add `bin/`, the global context block, a
project's enablement) is checked by one script, which repairs only when asked.

Migrated from R-INST-001, R-INST-006 and R-INST-007 of the earlier specification (SRC-17). Kept: one check
that names each fix and exits non-zero (R-INST-001.C2), report by default and repair only when asked, without
a model session (R-INST-006.C3–C6), one managed block between markers that is never rewritten when it differs
(R-INST-007.C1, C3, C4). Corrected: the check does not replace an outdated but unedited block (R-INST-007.C2);
it reports every differing block alike. Dropped: the build-age and leftover-installation checks
(R-INST-001.C5, C8), which the script does not make.
