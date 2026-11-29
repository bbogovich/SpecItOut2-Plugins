---
id: TC-2
title: Refusals and reconcile
verifies: [C1, C8, C9]
---

No automated test yet. `sio handoff --to X --tier design` in a project with no design tier is refused with
`this project holds …`; `sio reconcile` with no `upstream` is refused; with an upstream at its pin it prints
`"behind": false`, and after an upstream release it prints a dry run of the intake issues.
