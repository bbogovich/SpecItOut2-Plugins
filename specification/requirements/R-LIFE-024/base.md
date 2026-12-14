---
id: R-LIFE-024
title: Skills and agents
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-10, SRC-18]
reverse_engineered: true
hash: 5f61795334af
---

C1: Every skill MUST be defined once in `SpecItOut/src/skills.py` as a description and a body, and generated as `skills/<name>/SKILL.md` with front matter `name` and `description`.
C2: A generated skill MUST end with the tools note, and with the line on starting agents through `sio-delegate model <agent>` when its body names an agent in backticks.
C3: The build MUST refuse a skill folder not defined in `src/skills.py`, a skill whose `name` differs from its folder or has no description, and a skill longer than 80 lines.
C4: The plugin MUST define the skills `specitout-setup`, `sdd-init`, `sdd-issue-create`, `sdd-review-issues`, `sdd-define`, `sdd-ingest`, `sdd-design-triage`, `sdd-design`, `sdd-adopt-prototype`, `sdd-architect`, `sdd-specify`, `sdd-revise`, `sdd-apply`, `sdd-handoff`, `sdd-reconcile`, `sdd-decompose`, `sdd-implement`, `sdd-verify`, `sdd-review`, `sdd-test-plan`, `sdd-correct`, `sdd-capture`, `sdd-deliver`, `sdd-trace`, `sdd-research`, `sdd-issue-sync`, `sdd-build` and `publish-pages`.
C5: Every agent MUST be declared in `SpecItOut/src/agents/registry.json` with `name`, `description`, `stage`, `trigger`, `input`, `model`, `tools`, `policies`, `never` and `shared`, and its own text in `src/agents/bodies/<name>.md`.
C6: A generated agent MUST carry front matter `name`, `description`, `tools`, `model` and a `specitout` block (`plugin_version`, `stage`, `trigger`, `input`, `authority`), a generated-file marker, its body, a first step loading its policies (`sio-policy show …`, and `vault-policy …` for `vault-` topics), its `never` list and its shared blocks.
C7: The build MUST refuse an `agents/*.md` file whose agent is not in the registry.
<!-- file: TC-1.md -->
---
id: TC-1
title: Skill generation
verifies: [C1, C2, C3, C4]
---

No automated test in the test suites; the plugin build (`./build.sh`, which runs
`SpecItOut/scripts/build_plugin.py`) fails on any of C3's conditions. Check C4 by listing `skills/` in
`release/specitout/current`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Agent generation
verifies: [C5, C6, C7]
---

No automated test in the test suites; the plugin build generates `agents/<name>.md` and fails on an unregistered
file. Check one generated agent's front matter and its `## First: load your policies` section.
<!-- file: prose.md -->
Skills are short: rules live in policies and shared actions in scripts, so a skill says which policies, which
commands and what to hand back. The generator is `SpecItOut/scripts/build_plugin.py`.

Migrated from F-PIPE-1 C2 of the earlier definition (SRC-18): shared blocks inserted at build time. The research
spike agent (`researcher`) and skill (`sdd-research`) remain; the spike issue type is the issue client's.
