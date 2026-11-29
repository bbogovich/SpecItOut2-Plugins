---
id: F-DOCS-9
title: A design tier built from an outline and page plans
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 9
hash: e035521c55f5
source: [SRC-4]
reverse_engineered: true
---

G1: A design has many kinds of items (use cases, flows, screens, tokens) that read best on pages arranged by area and linked to each other, rather than in slots on fixed pages.
C1: A tier whose `.specitout/docs.json` entry says `"pages": "plans"` is assembled from `outline.md` (the navigation) and page plans in `narrative/` that place items with `each`, `list`, `include` and `diagram` directives.
C2: Each item kind renders through a template shipped with the plugin, which a file in the tier's `templates/` folder overrides.
C3: Links between items, to upstream definition items and to hand-written anchors are generated.
C4: A screen's mockup (a `.mockitdown` file, an image or `mockup.html`) is shown with its numbered callouts, and a flow's chart is generated from its node clauses.
C5: The check fails on an unresolved or downstream reference, a clause letter the kind does not allow, a mockup out of step with its callouts, a flow node leading nowhere, an item rendered twice or never, and an outline out of step with the page plans; `sio-docs coverage` warns about gaps without failing.
AC1: A use case with `serves: [F-1]` renders `**Serves.** [F-1](../definition/features.md#f-1-add-a-task)` when the definition is built into the same site.
AC2: The navigation in `mkdocs.yml` lists the outline's pages under the tier's prefix.
AC3: An item rendered in full on two pages fails the check with `rendered in full on 2 pages`.
