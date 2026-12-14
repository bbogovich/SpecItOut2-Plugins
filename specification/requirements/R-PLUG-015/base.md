---
id: R-PLUG-015
title: Printing policies on demand
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 15
source: [F-PLUG-4]
constrained_by: [A-PLUG-4, M-PLUG-2]
reverse_engineered: true
hash: 019470bb0148
---

C1: `sio-policy need TOPIC…` and `sio-policy show TOPIC…` MUST print each named topic once, in the order given, as `[POLICY <topic>]`, the text of the file the registry names for it, and `[/POLICY <topic>]`.
C2: A name that is not a registered topic MUST make the policy guard print `unknown policy topic(s): <names>. Known: <topics>` on standard error, print no policy, and exit 2.
C3: With `--session S [--agent A]`, `need` MUST print `[POLICY <topic>] already in this context — not repeated.` for each topic already marked for that context, print the others, and mark them.
C4: With `--session`, `show` MUST print every named topic and mark them.
C5: `sio-policy list` MUST print every topic with its summary, sorted by name.
C6: Without arguments, or with an unknown subcommand, the policy guard MUST print its usage and exit 2.
<!-- file: TC-1.md -->
---
id: TC-1
title: need with a session
verifies: [C1, C3]
---

`SpecItOut/tests/test_policy_guard.py`: "need --session prints the policy", "need --session de-duplicates".
<!-- file: TC-2.md -->
---
id: TC-2
title: Errors, show and list
verifies: [C2, C4, C5, C6]
---

VibeItOut's build step runs `bin/vio-policy list` (exit 0). Check: `sio-policy need nope` exits 2 with the
message and prints nothing on standard output; `sio-policy show issues-client --session x` twice prints the
policy both times; `sio-policy` alone exits 2. No automated test yet.
<!-- file: prose.md -->
`need` is the on-demand load; `show` is what generated agents run at start. `--session` serves hosts without
a post-tool hook: the command records and de-duplicates itself.
