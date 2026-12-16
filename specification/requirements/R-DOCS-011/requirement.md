---
id: R-DOCS-011
title: Rendering narrative pages
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 11
hash: 473f8f0f16dd
source: [F-DOCS-4]
constrained_by: [A-DOCS-3]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `build` MUST read every file under the tier's narrative folder (`narrative` in `.specitout/docs.json`, default `narrative/`), rendering Markdown pages and copying other files unchanged.
C2: `build` MUST replace each line `<!-- slot: <name> -->` with the items whose `page` resolves to that page — a `page_id` from the narrative pages' front matter, or a path ending in `.md` — and whose `slot` (default `main`) is that name, joined by the tier's `joiner` (default a blank line, `---` and a blank line).
C3: `build` MUST order the items of a slot by their numeric `order`, then by ID, and leave out items at `retired` or `removed` unless the tier sets `render_retired`.
C4: `build` MUST render an item as the collection's `heading` (default `### {id} — {title}`; a field the item lacks renders empty and an empty ` · ` part is removed), then `**Requires:** <IDs>` when it has prerequisites, then its `prose.md`, then each tracked file matching the collection's `render_files` patterns as `**<ID>.<file id> — <file title>**` and the file's body.
C5: For a collection with `render: clauses`, `build` MUST add the item's `level`, `tech`, `store`, `parent`, `scope`, `realizes`, `constrains` and `decisions` as bold facts joined by ` · `, and a table `| | Statement |` with one row per clause.
C6: `build` MUST write the pages into the tier's folder of the generated docs (`<docs>/<docs_prefix>`, or `<out>/<docs_prefix>` with `--out`) and delete the files there that it did not generate.
C7: `build` MUST print `<tier>: <n> pages, <m> items` for each tier it builds.
