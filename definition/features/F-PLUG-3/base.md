---
id: F-PLUG-3
title: Commands that run from anywhere, and a setup check
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 3
source: [SRC-3, SRC-12, SRC-17]
requires: [F-PLUG-1]
reverse_engineered: true
hash: b731cb2d1db1
---

G1: Developers and agents call the plugins' commands from any working directory, through Claude Code's plugin PATH, a `~/.local/bin` entry or a symbolic link, and need one check that tells them what outside the plugin is missing.
C1: Every command in a plugin's `bin/` runs when called through a symbolic link from any directory.
C2: `sio` dispatches lifecycle, stage, graduation and template commands to the plugin's scripts and everything else to the bundled issue and specification client.
C3: A `~/.local/bin` entry routes `sio`, `sio-docs`, `sio-policy` and `sio-cost` to VibeItOut's matching `vio…` command in a prototype project (and its docs worktree), and to SpecItOut's elsewhere.
C4: `scripts/check_setup.sh` reports, one line per problem with its fix, what SpecItOut needs outside the plugin for Claude Code, Qwen Code or OpenCode, and with `--repair` fixes what it can without a judgement call.
C5: The plugins' rules in the host's global instructions file live in one managed block between marker lines; the check adds the block when it is missing and never overwrites a block that differs.
C6: The issue and specification client always answers with exactly one JSON document on standard output, errors included.
AC1: Each launcher of each staged plugin, called through a symbolic link in an unrelated directory, starts without a "No such file" or `_py.sh` error.
AC2: `sio-policy` called through the `~/.local/bin` wrapper in a prototype project runs VibeItOut's `vio-policy`.
AC3: After `check_setup.sh --repair`, a second run reports no `~/.local/bin` problem.
AC4: An argument error from the client exits 2 with an `error` key on standard output.
<!-- file: prose.md -->
**Problem.** Commands reached through links lost track of their plugin, and a session in a prototype could
silently run SpecItOut's `sio` instead of VibeItOut's.

**Change.** Every launcher resolves its own links before locating the plugin. A routing script picks the
plugin by the nearest project manifest. One script checks and repairs the setup a plugin cannot carry itself.

Migrated from R-INST-001, R-INST-006 and R-INST-007 of the earlier specification (SRC-17): the single setup
check, its repair-only-when-asked behaviour and the managed global block hold as built (R-PLUG-013).
