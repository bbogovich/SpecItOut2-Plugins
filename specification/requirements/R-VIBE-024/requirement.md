---
id: R-VIBE-024
title: Skills and agents
status: active
version: 0.3.0
rev: 1
page: VIBE.1
slot: reqs
order: 24
source: [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8, SRC-19]
constrained_by: [A-VIBE-4]
reverse_engineered: true
hash: fbebf9320def
---

C1: The build MUST generate `skills/<name>/SKILL.md` from `src/skills.py` for exactly the skills `vibe-init`, `vibe-change`, `vibe-plan`, `vibe-run`, `vibe-answer`, `vibe-audit`, `vibe-status` and `vibe-graduate`, each with front matter `name` and `description`, and MUST fail on a skill folder that `src/skills.py` does not define.
C2: The build MUST fail when a skill's description exceeds 40 words or its body 165 words, or an agent's description 40 words.
C3: A skill that names an agent MUST tell the reader to start it with the model `vio-delegate model <agent>` returns.
C4: The build MUST generate `agents/<name>.md` from `src/agents/registry.json` and `src/agents/bodies/` for `prototype-planner`, `prototype-implementer`, `definition-auditor`, `design-auditor`, `specification-auditor`, `code-auditor` and `site-auditor`, each with its tools, model, effort, a first step loading its policies with `vio-policy show`, and its "What you never do" list, and MUST fail on an agent file not in the registry.
C5: `prototype-planner` and `prototype-implementer` MUST run on the model `opus` by default, the planner at effort `high` and the implementer at `medium`, and the auditors on `sonnet` at `medium`.
C6: `code-auditor` MUST have no `Edit` or `Write` tool.
C7: The vibe-change skill MUST file complete issues at the label `ready`, enqueue them with `--plan`, and never write code.
C8: The vibe-run skill MUST start `prototype-implementer` on `sonnet` for an issue labelled `refactor` when no override is configured, and on `opus` when the issue says it is complex or an earlier attempt failed for a reason other than a question.
C9: `prototype-implementer` MUST have `autoCompactWindow` 160000.
C10: The vibe-status skill MUST run forked (`context: fork`) on `haiku` at effort `low`, and no other skill may set a model.
