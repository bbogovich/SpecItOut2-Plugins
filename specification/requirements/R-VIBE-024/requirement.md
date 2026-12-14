---
id: R-VIBE-024
title: Skills and agents
status: active
version: 0.5.0
rev: 2
page: VIBE.1
slot: reqs
order: 24
source: [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8, SRC-19, SRC-21]
constrained_by: [A-VIBE-4]
reverse_engineered: true
hash: 1763af7ff300
---

C1: The build MUST generate `skills/<name>/SKILL.md` from `src/skills.py` for exactly the skills `vibe-init`, `vibe-change`, `vibe-plan`, `vibe-run`, `vibe-answer`, `vibe-audit`, `vibe-status` and `vibe-graduate`, each with front matter `name` and `description`, and MUST fail on a skill folder that `src/skills.py` does not define.
C2: The build MUST fail when a skill's description exceeds 40 words or its body 165 words, or an agent's description 40 words.
C3: A skill that names an agent MUST tell the reader to pass the `model` the session start lists as that agent's override, else none.
C4: The build MUST generate `agents/<name>.md` from `src/agents/registry.json` and `src/agents/bodies/` for `prototype-planner`, `prototype-implementer`, `definition-auditor`, `design-auditor`, `specification-auditor`, `code-auditor` and `site-auditor`, each with its tools, model, effort, a first step loading its policies with `vio-policy show`, and its "What you never do" list, and MUST fail on an agent file not in the registry.
C5: `prototype-planner` and `prototype-implementer` MUST run on the model `opus` by default, the planner at effort `high` and the implementer at `medium`, and the auditors on `sonnet` at `medium`.
C6: `code-auditor` MUST have no `Edit` or `Write` tool.
C7: The vibe-change skill MUST file complete issues at the label `ready`, enqueue them with `--plan`, and never write code.
C8: The vibe-run skill MUST start `prototype-implementer` on `sonnet` for an issue labelled `refactor` when no override is configured, and on `opus` when the issue says it is complex or an earlier attempt failed for a reason other than a question.
C9: `prototype-implementer` MUST have `autoCompactWindow` 160000.
C10: The vibe-status skill MUST run forked (`context: fork`) on `haiku` at effort `low`, and no other skill may set a model.
C11: `prototype-implementer` MUST load at its start the policies `vibe-flow`, `agent-contract`, `issues-client`, `spec-format`, `change-control`, `docs-sites`, `cost`, `versioning` and `profiles`, and `design-format` only when the docs worktree has a design tier.
C12: The vibe-audit skill MUST file one audit issue, give its number to every auditor and close it at the end, run `code-auditor` alongside the others, and run the auditors that commit one after another: definition, design, specification, site. An auditor MUST NOT file an audit issue.
C13: The vibe-audit skill and the `vibe-audit` policy MUST take an audit as due when `vio health` reports `audit_due`, before graduation and on request.
C14: The vibe-run skill MUST stop its loop on `held_by_health`, report the held features and suggest an audit or a refactor, and MUST NOT pass `--allow-red` unless the developer asked for it.
