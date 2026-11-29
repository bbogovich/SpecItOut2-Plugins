---
id: TC-2
title: Applied bootstrap
verifies: [C5, C6, C7, C8, C9]
---

`SpecItOut/tests/test_init_design.py`: `standalone: init applied` with `--impl-kind cli --lang python --no-scaffold`, and
`SpecItOut/tests/test_init_layouts.py`'s brief case with `--impl-kind app`. The scaffold order, the environment, the missing-tool report, the
`CLAUDE.md` merge and the docs worktree have no automated test yet: apply a template with a `scaffold` command on
a machine without its tool and check `scaffold_run` lists it with `not installed`, the repository has one commit
`Initialize …`, and `git worktree list` shows `<repository>.docs` on `docs`.
