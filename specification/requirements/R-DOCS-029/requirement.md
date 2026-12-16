---
id: R-DOCS-029
title: Tier configuration templates
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 29
hash: 30effdb203a5
source: [F-DOCS-1]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `shared/templates/docs.definition.json` MUST define a definition tier (source `definition`, version key `def_version`, joiner a blank line, external prefixes `SRC-` and `R-`) with the collections `requirements` (folder `features`, file `requirement.md`, heading `### {id} · {alias} — {title}`, rendering `usecases/*.md`, template `G1`, `C1`, `AC1`) and `design` (folder `design`, file `design.md`, rendered as clauses with `layout.md`, template `E1`, `S1`, `I1`).
C2: `shared/templates/docs.specification.json` MUST define a specification tier (source `spec`, version key `spec_version`) with the collections `requirements` (heading `### {id} — {title}`, the default template), and `architecture` (`element.md`, template `P1`, `U1`, `K1`), `model` (`entity.md`, template `F1`, `R1`, `I1`) and `decisions` (`decision.md`, template `D1`, `O1`), these three rendered as clauses under the heading `#### {id} — {title}`.
C3: `shared/templates/docs.design.json` MUST define a page-plan design tier (source `design`, version key `design_version`, upstream `definition`) with its `id_pattern`, tracked `.md`, `.html`, `.mmd`, `.mockitdown`, `.css` and `.svg`, binary `.png`, `.jpg`, `.jpeg`, `.gif` and `.webp`, external prefixes `F-`, `PER-` and `SRC-`, the label `all` → `All personas`, and one collection per design kind with its ID prefixes, clause letters and view as policy design-format lists them.
C4: Each tier template's `title` MUST be `{{name}} Definition`, `{{name}} Design` or `{{name}} Specification`, the project's name replacing `{{name}}` at initialization.
C5: `shared/templates/definition/` and `shared/templates/specification/` MUST hold the tier's `VERSION` (0.1.0), `site.yml`, `changes/0.1.0.md`, `primer/`, `narrative/index.md` and `narrative/meta/change-history.md`, the definition also `areas.md` with the area `GEN`; `shared/templates/design/` MUST hold `VERSION`, `areas.md`, `outline.md`, `narrative/index.md` and the render templates `item`, `summary`, `usecase`, `usecase.row`, `flow`, `screen`, `screen.row` and `journey` under `templates/`.
