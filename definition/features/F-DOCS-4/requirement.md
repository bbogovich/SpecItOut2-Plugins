---
id: F-DOCS-4
title: A documentation site compiled from the items
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 4
hash: befcf1e5a58e
source: [SRC-1, SRC-5, SRC-18]
reverse_engineered: true
---

G1: People read documents as pages of a site; the pages must show the items exactly as recorded, with their history, and are never edited by hand.
C1: `sio-docs build` compiles each tier's narrative pages, placing the items at each page's `<!-- slot: … -->` markers, into the generated `docs/` folder.
C2: Each narrative page has a permanent `page_id` in its front matter, which items name in their `page` key.
C3: The generated pages carry revision-history rows and page versions for every item change, a generated change history, and Mermaid diagrams of the model and the components.
C4: The site configuration `mkdocs.yml` is generated from the hand-written `site.yml`, whose navigation lists every page.
C5: A first `requirements.txt` naming the site's Python packages is written beside `mkdocs.yml`; the site builds with Zensical unless `.specitout/docs.json` says `"generator": "mkdocs"`.
C6: The site can be rebuilt as it stood at any released version.
AC1: After `build`, every narrative page appears under `docs/<tier prefix>` with its items' headings, prose and clauses in place of the slot markers.
AC2: In a Zensical site that uses `pymdownx` extensions, the generated `requirements.txt` names `zensical>=0.1.4,<0.2` and `pymdown-extensions>=10,<14`.
AC3: `build --at <version> --out <dir>` writes the pages as they stood at that version.
