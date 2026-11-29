---
id: TC-1
title: SpecItOut build step in a full build
verifies: [C1, C2, C3, C4, C5, C6, C7, C8, C9]
---

Run by `build.py` on every build; its summary line `specitout <version>: <n> agents, <m> skills — OK` is
printed. Check a released agent, e.g. `release/specitout/current/agents/implementer.md`: front matter
`model: sonnet`, a `specitout:` block, the generated marker, "## What you never do". Renaming a skill's
`name:` makes the step print `FAIL <skill>: name does not match the folder` and the build exit 1. No
automated test of the step itself yet.
