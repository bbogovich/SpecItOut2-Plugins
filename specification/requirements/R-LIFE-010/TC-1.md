---
id: TC-1
title: Start and record
verifies: [C1, C2, C3, C4, C5, C6, C7]
---

No automated test yet. In a consolidated project, `sio change start 7 F-1` checks out `change/7` and creates
`F-1/.draft/`; `sio change start 7 --new F-2=requirements:features.md::New` creates F-2 in slot `main`; `sio change
record 7 --summary "x (#7)"` writes a `CR-n.md` naming `#7` in each drafted item. In a prototype, `sio change start`
prints `"branch": null` and the current branch is unchanged.
