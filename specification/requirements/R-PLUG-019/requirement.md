---
id: R-PLUG-019
title: Policy audit
status: active
version: 0.5.1
rev: 2
page: PLUG.1
slot: reqs
order: 19
source: [F-PLUG-4, F-PLUG-8, SRC-21]
constrained_by: [A-PLUG-4, M-PLUG-2]
reverse_engineered: true
hash: b989b47b0bdd
---

C1: `policy.py audit` MUST report each registry topic whose file is missing from `policies/`.
C2: The policy audit MUST report each `policies/*.md` file that no topic names.
C3: The policy audit MUST report each topic a skill or agent requests with `policy need|show` that is not registered, ignoring `TOPIC`, `<topic>` and names starting with `…`.
C4: The policy audit MUST report each `${CLAUDE_PLUGIN_ROOT}/<path>` in a skill or agent whose file does not exist.
C5: The policy audit MUST report each topic that no skill or agent requests and that has no `bash`, `paths` or `profile` rule.
C6: The policy audit MUST report a sentence of fourteen or more words that appears in two policy files.
C7: The policy audit MUST print `sio-policy audit: <n> topics, <m> skill/agent files — OK` or `… <k> problem(s)`, and exit 1 when it found a problem.
C8: The policy audit MUST report each skill or agent whose text uses, as an instruction in a code span or block, a command governed by a topic that the skill or agent does not request, naming file, command and topic.
