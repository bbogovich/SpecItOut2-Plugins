---
id: R-PLUG-019
title: Policy audit
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 19
source: [F-PLUG-4, F-PLUG-8]
constrained_by: [A-PLUG-4, M-PLUG-2]
reverse_engineered: true
hash: 0327ca862aba
---

C1: `policy.py audit` MUST report each registry topic whose file is missing from `policies/`.
C2: The policy audit MUST report each `policies/*.md` file that no topic names.
C3: The policy audit MUST report each topic a skill or agent requests with `policy need|show` that is not registered, ignoring `TOPIC`, `<topic>` and names starting with `…`.
C4: The policy audit MUST report each `${CLAUDE_PLUGIN_ROOT}/<path>` in a skill or agent whose file does not exist.
C5: The policy audit MUST report each topic that no skill or agent requests and that has no `bash`, `paths` or `profile` rule.
C6: The policy audit MUST report a sentence of fourteen or more words that appears in two policy files.
C7: The policy audit MUST print `sio-policy audit: <n> topics, <m> skill/agent files — OK` or `… <k> problem(s)`, and exit 1 when it found a problem.
<!-- file: TC-1.md -->
---
id: TC-1
title: Audit at build
verifies: [C1, C2, C3, C4, C5, C6, C7]
---

Run by the SpecItOut and VibeItOut build steps (R-PLUG-008.C7, R-PLUG-009.C5) and by `check_setup.sh` on every
build or check. Check: adding an unregistered `policies/x.md` to a plugin fails its build with "policies/x.md
is in no registry topic"; copying a long sentence from one policy into another fails it with "rule stated
twice". No automated test of the failing cases yet.
<!-- file: prose.md -->
Each rule lives in exactly one policy; the audit enforces that, and that every policy can load.
