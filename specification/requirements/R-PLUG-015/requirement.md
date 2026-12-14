---
id: R-PLUG-015
title: Printing policies on demand
status: active
version: 0.5.0
rev: 1
page: PLUG.1
slot: reqs
order: 15
source: [F-PLUG-4, SRC-21]
constrained_by: [A-PLUG-4, M-PLUG-2]
reverse_engineered: true
hash: af8c16a535ee
---

C1: `sio-policy need TOPIC…` and `sio-policy show TOPIC…` MUST print each named topic once, in the order given, as `[POLICY <topic>]`, the text of the file the registry names for it, and `[/POLICY <topic>]`.
C2: A name that is not a registered topic MUST make the policy guard print `unknown policy topic(s): <names>. Known: <topics>` on standard error, print no policy, and exit 2.
C3: With `--session S [--agent A]`, `need` MUST print `[POLICY <topic>] already in this context — not repeated.` for each topic already marked for that context, print the others, and mark them.
C4: With `--session`, `show` MUST print every named topic and mark them.
C5: `sio-policy list` MUST print every topic with its summary, sorted by name.
C6: Without arguments, or with an unknown subcommand, the policy guard MUST print its usage and exit 2.
C7: The name `profiles` in `need` and `show` MUST stand for the topics in `implementation.profiles` of the project's `.specitout/sdd.json` (none when there are none), in the printed text and in the marks.
