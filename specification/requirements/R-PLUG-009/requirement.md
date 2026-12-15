---
id: R-PLUG-009
title: VibeItOut build step
status: active
version: 0.3.0
rev: 1
page: PLUG.1
slot: reqs
order: 9
source: [F-PLUG-8, F-PLUG-2, SRC-19]
constrained_by: [A-PLUG-2]
requires: [R-PLUG-003]
reverse_engineered: true
hash: 10e029a91537
refs: [R-PLUG-008]
pins: [specification@0.5.1]
---

C1: The VibeItOut build step (`scripts/build_vibeitout.py --runtime <runtime>`) MUST replace `lib/specitout` with a copy of `<runtime>/specitout` without caches, `.DS_Store` files or anything named `mcp`.
C2: In the bundled `*.py` files the VibeItOut build step MUST replace `prog="sio"` with `prog="vio"` and a backquoted `` `sio`` or `` `sio-docs`` followed by a space or a backquote with `` `vio`` or `` `vio-docs``, leaving module names unchanged.
C3: The VibeItOut build step MUST generate skills with `src/skills.py` and agents from `src/agents/registry.json`, each agent with `model`, `effort`, `autoCompactWindow` (when given) and a `vibeitout` block (`plugin_version`, `role`, `input`), the marker naming `scripts/build_vibeitout.py`, and a `vio-policy show …` section when it names policies.
C4: A skill description or agent description MUST be at most 40 words, and a skill body (before a `Tools:` line) at most 165 words.
C5: The VibeItOut build step MUST run `scripts/policy.py audit` and report its FAIL lines.
C6: Within 60 seconds each, `bin/vio-docs --help`, `bin/vio-policy list`, `bin/vio templates list`, `bin/vio run --help` and `bin/vio health --help` MUST exit 0, `bin/vio issues --help` 0 or 2, and `bin/vio-cost --help` and `bin/vio-delegate --help` 0, 1 or 2.
C7: On any problem the VibeItOut build step MUST print each as `FAIL <problem>` and exit 1; otherwise print `vibeitout <version>: <n> skills, <m> agents, <k> own policies — OK`.
C8: The VibeItOut build step MUST report the same agent problems as the SpecItOut build step (R-PLUG-008.C10).
