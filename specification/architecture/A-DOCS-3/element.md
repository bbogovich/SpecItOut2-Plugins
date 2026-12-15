---
id: A-DOCS-3
title: Site compiler and checker
status: active
version: 0.5.3
rev: 1
page: ARCH.DOCS
slot: elements
order: 3
hash: 9082b1eaa63b
realizes: [F-DOCS-4, F-DOCS-5]
level: module
reverse_engineered: true
refs: [A-DOCS-2, A-DOCS-4, A-DOCS-5]
---

P1: provides, in `shared/lib/sio_build.py`: `build_tier`, `render_item`, `merge_history`, `diagram`, `build_site_config`, `write_site_requirements` and `write_map`
P2: provides: `check_tier` (`shared/lib/sio_build.py`)
U1: uses A-DOCS-2 — item states, replay and states at a version
U2: uses A-DOCS-5 — tiers built from page plans
U3: uses A-DOCS-4 — upstream items for citation checks
K1: The generated docs folder and `mkdocs.yml` MUST be written only by `build`.
K2: The check MUST rebuild into a scratch folder and compare, never trust the generated docs folder.
D1: owns: the generated `docs/`, `mkdocs.yml`, a first `requirements.txt` and `primer/map.md`
