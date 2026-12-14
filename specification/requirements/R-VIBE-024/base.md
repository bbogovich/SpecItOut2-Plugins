---
id: R-VIBE-024
title: Skills and agents
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 24
source: [F-VIBE-3, F-VIBE-4, F-VIBE-6, F-VIBE-7, F-VIBE-8]
constrained_by: [A-VIBE-4]
reverse_engineered: true
hash: 9889fbebeaa9
---

C1: The build MUST generate `skills/<name>/SKILL.md` from `src/skills.py` for exactly the skills `vibe-init`, `vibe-change`, `vibe-plan`, `vibe-run`, `vibe-answer`, `vibe-audit`, `vibe-status` and `vibe-graduate`, each with front matter `name` and `description`, and MUST fail on a skill folder that `src/skills.py` does not define.
C2: The build MUST fail when a skill's description exceeds 40 words or its body 165 words, or an agent's description 40 words.
C3: A skill that names an agent MUST tell the reader to start it with the model `vio-delegate model <agent>` returns.
C4: The build MUST generate `agents/<name>.md` from `src/agents/registry.json` and `src/agents/bodies/` for `prototype-planner`, `prototype-implementer`, `definition-auditor`, `design-auditor`, `specification-auditor`, `code-auditor` and `site-auditor`, each with its tools, model, a first step loading its policies with `vio-policy show`, and its "What you never do" list, and MUST fail on an agent file not in the registry.
C5: `prototype-planner` and `prototype-implementer` MUST run on the model `opus`, and the auditors on `sonnet`.
C6: `code-auditor` MUST have no `Edit` or `Write` tool.
C7: The vibe-change skill MUST file complete issues at the label `ready`, enqueue them with `--plan`, and never write code.
<!-- file: TC-1.md -->
---
id: TC-1
title: Generated skills and agents
verifies: [C1, C2, C3, C4]
---

`VibeItOut/scripts/build_vibeitout.py` (run by `./build.sh`): `main()` runs `src/skills.py` (which raises on a stray skill folder), writes `agents/*.md` with `gen_agents()` and fails on an agent file not in the registry; `check_skills()` and `check_agents()` enforce the word budgets. The release's `skills/` holds the eight folders of C1.
<!-- file: TC-2.md -->
---
id: TC-2
title: Models, tools and the vibe-change contract
verifies: [C5, C6, C7]
---

`VibeItOut/src/agents/registry.json` gives `opus` to the planner and implementer and `sonnet` to the five auditors, and `code-auditor` the tools `Bash`, `Read`, `Glob`, `Grep` only; the `vibe-change` entry of `VibeItOut/src/skills.py` files with `--label ready` and enqueues with `--plan`. No automated test yet.
<!-- file: prose.md -->
Skills are short and name the policies and commands their steps need; the rules themselves live once,
in the policies (A-VIBE-5).
