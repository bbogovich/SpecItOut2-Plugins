---
id: R-LIFE-024
title: Skills and agents
status: active
version: 0.5.0
rev: 2
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-10, SRC-18, SRC-19, SRC-21]
reverse_engineered: true
hash: af6417b571ff
---

C1: Every skill MUST be defined once in `SpecItOut/src/skills.py` as a description and a body, and generated as `skills/<name>/SKILL.md` with front matter `name` and `description`.
C2: A generated skill MUST end with the tools note, and, when its body names an agent in backticks, with the line on starting agents: pass the `model` the session start lists as that agent's override, else none.
C3: The build MUST refuse a skill folder not defined in `src/skills.py`, a skill whose `name` differs from its folder or has no description, and a skill longer than 80 lines.
C4: The plugin MUST define the skills `specitout-setup`, `sdd-init`, `sdd-issue-create`, `sdd-review-issues`, `sdd-define`, `sdd-ingest`, `sdd-design-triage`, `sdd-design`, `sdd-adopt-prototype`, `sdd-architect`, `sdd-specify`, `sdd-revise`, `sdd-apply`, `sdd-handoff`, `sdd-reconcile`, `sdd-decompose`, `sdd-implement`, `sdd-verify`, `sdd-review`, `sdd-test-plan`, `sdd-correct`, `sdd-capture`, `sdd-deliver`, `sdd-trace`, `sdd-research`, `sdd-issue-sync`, `sdd-build` and `publish-pages`.
C5: Every agent MUST be declared in `SpecItOut/src/agents/registry.json` with `name`, `description`, `stage`, `trigger`, `input`, `model`, `effort`, `tools`, `policies`, `never` and `shared`, and its own text in `src/agents/bodies/<name>.md`.
C6: A generated agent MUST carry front matter `name`, `description`, `tools`, `model`, `effort` and a `specitout` block (`plugin_version`, `stage`, `trigger`, `input`, `authority`), a generated-file marker, its body, a first step loading its policies (`sio-policy show …`, and `vault-policy …` for `vault-` topics), its `never` list and its shared blocks.
C7: The build MUST refuse an `agents/*.md` file whose agent is not in the registry.
C8: `definition-author`, `definition-reviewer`, `prototype-analyst`, `ux-designer`, `ux-reviewer`, `verdict-drafter`, `architecture-author`, `architecture-reviewer`, `spec-author`, `spec-reviewer`, `issue-reviewer` and `challenger` MUST run on `opus` at effort `high`.
C9: `ingest-analyst`, `researcher`, `design-triager`, `queue-analyst`, `implementer`, `tester`, `release-scribe` and `issue-sync-resolver` MUST run on `sonnet` at effort `medium`.
C10: `spec-reader`, `review-packer`, `test-planner` and `project-initializer` MUST run on `haiku`, `spec-reader` and `review-packer` at effort `low` and the other two at `medium`.
C11: `implementer` MUST have `autoCompactWindow` 160000.
C12: The skills `sdd-trace` and `sdd-build` MUST run forked (`context: fork`) on `haiku` at effort `low`, and no other skill may set a model.
C13: The sdd-review-issues skill MUST start `issue-reviewer` on `sonnet` for an issue that is not a bug when no override is configured.
C14: The sdd-revise skill MUST record and validate the change before its review, and delegate `definition-reviewer` for a definition item, `ux-reviewer` for a design item and `spec-reviewer` for a specification item.
C15: The shared result block MUST say that a result shape given in the agent's own text replaces it.
C16: The sdd-review-issues skill MUST also collect open issues still labelled `under-review`.
