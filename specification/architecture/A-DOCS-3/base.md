---
id: A-DOCS-3
title: Site compiler and checker
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: elements
order: 3
hash: 72d74f307f39
realizes: [F-DOCS-4, F-DOCS-5]
level: module
reverse_engineered: true
---

P1: provides: `build_tier`, `render_item`, `merge_history`, `diagram`, `build_site_config`, `write_site_requirements` and `write_map`
P2: provides: `check_tier`
U1: uses A-DOCS-2 — item states, replay and states at a version
U2: uses A-DOCS-5 — tiers built from page plans
U3: uses A-DOCS-4 — upstream items for citation checks
K1: The generated docs folder and `mkdocs.yml` MUST be written only by `build`.
K2: The check MUST rebuild into a scratch folder and compare, never trust the generated docs folder.
D1: owns: the generated `docs/`, `mkdocs.yml`, a first `requirements.txt` and `primer/map.md`
<!-- file: prose.md -->
Turns Tier A into the site and checks that the two agree.
