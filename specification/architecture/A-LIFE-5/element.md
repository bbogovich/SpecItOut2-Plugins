---
id: A-LIFE-5
title: Skill and agent sources
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-10]
reverse_engineered: true
hash: 65d0abd5722f
---

P1: provides: the skill sources `SpecItOut/src/skills.py` (28 skills) and the agent registry `SpecItOut/src/agents/registry.json` with the bodies in `src/agents/bodies/` (24 agents)
P2: provides: the generated `skills/<name>/SKILL.md` and `agents/<name>.md`, written by `SpecItOut/scripts/build_plugin.py`
U1: uses the policies in `shared/policies/` and `SpecItOut/policies/` — each skill and agent names the topics it loads
K1: Generated skill and agent files MUST NOT be edited; their sources MUST be.
K2: A skill MUST be at most 80 lines; procedure belongs in scripts or policies.
