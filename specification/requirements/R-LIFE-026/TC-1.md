---
id: TC-1
title: Routing
verifies: [C1, C2, C3, C5]
---

`SpecItOut/tests/test_launchers.py`: `<cmd> in a prototype goes to VibeItOut's <vcmd>`, `<cmd> in an implementation goes to SpecItOut`,
`outside any project goes to SpecItOut`, `a prototype's docs worktree goes to VibeItOut`, `an implementation's docs
worktree goes to SpecItOut`, `docs.json outside any git repository goes to SpecItOut`, `an explicit VibeItOut root
that lacks the command falls back to the sibling` and `a written wrapper runs VibeItOut's vio-policy in a
prototype`.
