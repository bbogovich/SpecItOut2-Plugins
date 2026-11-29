---
id: TC-2
title: Design tier
verifies: [C2, C3, C5, C7]
---

`VibeItOut/tests/test_vibe.py`: `DesignTier.test_01_init_with_design` — with `--design yes` the tiers include `design`, `docs.json` has `upstream: ["definition"]`, no `design` collection in the definition, `SCR-` in the specification's external prefixes, `design/outline.md` present, `design/templates/` absent, and the built `mkdocs.yml` has the Design section between Definition and Specification.
