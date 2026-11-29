---
id: A-VIBE-4
title: Skills and agents sources
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: elements
order: 4
realizes: [F-VIBE-1, F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8]
level: module
reverse_engineered: true
hash: b1390cc16d69
---

P1: provides: the skills `vibe-init`, `vibe-change`, `vibe-plan`, `vibe-run`, `vibe-answer`, `vibe-audit`, `vibe-status` and `vibe-graduate` (`src/skills.py` → `skills/<name>/SKILL.md`)
P2: provides: the agents `prototype-planner`, `prototype-implementer`, `definition-auditor`, `design-auditor`, `specification-auditor`, `code-auditor` and `site-auditor` (`src/agents/registry.json` and `src/agents/bodies/` → `agents/<name>.md`)
U1: uses A-VIBE-1 — the commands the skills and agents run
U2: uses A-VIBE-5 — the policies each skill and agent loads first
K1: A skill MUST name policies and commands rather than restate rules, within the word budgets of R-VIBE-024.
K2: The generated `skills/` and `agents/` MUST NOT be edited by hand; `scripts/build_vibeitout.py` rewrites them.
