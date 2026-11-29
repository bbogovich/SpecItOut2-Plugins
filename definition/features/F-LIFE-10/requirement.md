---
id: F-LIFE-10
title: Skills and agents for every stage, on three hosts
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-12, SRC-18]
reverse_engineered: true
hash: 71ba2039d5f6
---

G1: Each lifecycle stage needs a skill that runs it and agents that draft its work, available on every supported host, with the same commands reaching the right plugin.
C1: The plugin ships one skill per lifecycle step (`sdd-init`, `sdd-define`, `sdd-ingest`, …, `publish-pages`), each short and naming the policies and commands it uses.
C2: The plugin ships agents for every stage, each with its stage, trigger, model, tools, the policies it loads first and what it never does.
C3: The plugin runs on Claude Code, Qwen Code and OpenCode; a setup check reports each missing piece with the command that fixes it.
C4: `sio`, `sio-docs`, `sio-policy` and `sio-cost` reach VibeItOut's launchers inside a prototype and SpecItOut's elsewhere.
AC1: Every generated skill has front matter whose `name` matches its folder and is at most 80 lines.
AC2: In a prototype project, `sio-docs` runs VibeItOut's `vio-docs`.
AC3: `check_setup.sh --repair` replaces a stale `~/.local/bin` entry with a wrapper, after which the check reports no entry.
