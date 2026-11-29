---
id: TC-1
title: Generated skills and agents
verifies: [C1, C2, C3, C4]
---

`VibeItOut/scripts/build_vibeitout.py` (run by `./build.sh`): `main()` runs `src/skills.py` (which raises on a stray skill folder), writes `agents/*.md` with `gen_agents()` and fails on an agent file not in the registry; `check_skills()` and `check_agents()` enforce the word budgets. The release's `skills/` holds the eight folders of C1.
