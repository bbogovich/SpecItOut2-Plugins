---
id: TC-2
title: Pages workflow and publish hint
verifies: [C3, C4]
---

`VibeItOut/tests/test_vibe.py`: the `pages.yml` of a prototype with a design tier sets `MOCKITDOWN_SOURCE: git+https://github.com/bbogovich/mockitdown@main#subdirectory=python` on the install step, and one without a design tier does not mention it. `SpecItOut/tests/test_launchers.py` (or a new shell test): `publish_pages.sh` in a site whose `requirements.txt` names mockitdown, with `MOCKITDOWN_SOURCE` unset and no zensical, prints the `MOCKITDOWN_SOURCE` hint.
