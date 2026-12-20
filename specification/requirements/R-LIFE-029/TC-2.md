---
id: TC-2
title: Pages workflow and publish hint
verifies: [C3, C4]
---

`VibeItOut/tests/test_vibe.py`: the `pages.yml` of a prototype with a design tier installs `requirements.txt` as written and mentions no `MOCKITDOWN_SOURCE` or mockitdown source URL, and one without a design tier does not mention mockitdown. `SpecItOut/tests/test_launchers.py` (or a new shell test): `publish_pages.sh` in a site whose `requirements.txt` names mockitdown, with no mockitdown package and no zensical in the environment, prints the line `mockitdown[markdown]>=0.5,<0.6` in its hint.
