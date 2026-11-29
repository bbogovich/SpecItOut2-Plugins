---
id: R-DOCS-023
title: "Design tier: page plans and templates"
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 23
hash: d0a043057af8
source: [F-DOCS-9]
constrained_by: [A-DOCS-5]
reverse_engineered: true
---

C1: A tier with `"pages": "plans"` MUST be built by the page-plan site from the page plans under its narrative folder, other files there being copied as assets, and not from slots.
C2: The page-plan site MUST replace a line `<!-- each: <collection> [filters] -->` with every matching item rendered in full, `<!-- list: <collection> [filters] template=<view> -->` with the view's first two lines (default view `summary`) followed by one row per item, `<!-- include: <ID> [as=<view>] -->` with that item, and `<!-- diagram: <ID> -->` with the flow's chart.
C3: The page-plan site MUST select items by `prefix=` (ID prefixes) and by any front-matter field (`key=v1,v2`), leave out retired and removed items unless the tier sets `render_retired`, and order them by `order`, then by ID in natural order.
C4: The page-plan site MUST render an item through the template `<view>.md` found first in the tier's `templates/` folder and then in the plugin's `shared/templates/design/templates/`, else `item.md` from either, else a built-in heading, prose and clause table; the view is the collection's `view`, default `item`.
C5: The page-plan site MUST expand in templates and page plans `{{id}}`, `{{anchor}}` (the lower-case ID), `{{title}}`, any front-matter field, `{{prose}}`, a clause letter (`{{G}}`, its clauses' text joined), `{{numbered S}}`, `{{list S}}`, `{{bullets X with step}}`, `{{rows E}}`, `{{clauses}}`, `{{mockup}}`, `{{diagram}}`, `{{file NAME as=<fence>}}`, `{{count <collection> [filters]}}` and `{{area title|stage|personas|code|slug}}`, leaving any other expression as written.
C6: The page-plan site MUST expand `{{link F}}` and `{{links F}}` to links to the IDs in field F (`id` the item itself, `^rel` the items whose `rel` cites it, `a.b` field b of the items in a; `as=title` for title text), `{{expr|default}}` and `{{expr|=field}}` defaults, `strip=` and the sections `{{#field}}…{{/field}}` and `{{^field}}…{{/field}}`.
C7: An item's home MUST be the first page rendering it in full, at the anchor of its lower-case ID; a page plan's `about: [ID]` MUST make it the home of those IDs; a hand-written anchor `{ #<id> }` spelling a design ID MUST be that ID's home; an upstream item of the same site MUST link to its page there.
C8: `{{mockup}}` MUST render `mockup.html`, else the first `.mockitdown` file as a fenced `mockitdown` block, else the first top-level image copied to `assets/items/<ID>/<file>` with a numbered marker at each callout's position, followed by the callouts of `callouts.md` as a `calloutlist`.
C9: A flow's chart MUST be its `chart.mmd` when present, else a Mermaid `flowchart TD` generated from its `N` clauses (`<kind> "<label>" [<SCREEN>] → N2 "<edge>" | N3`, kinds start, action, decision, gate, agent, end).
C10: The page-plan site MUST drop the plan-only keys `area`, `about` and `page_id` from a page plan's front matter and keep the others.
