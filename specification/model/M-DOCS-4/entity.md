---
id: M-DOCS-4
title: Documents configuration
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: entities
order: 4
hash: d0d068c433c6
reverse_engineered: true
---

F1: docs: path — the generated docs folder, default `docs`
F2: site: path — the hand-written site file, default `site.yml`
F3: mkdocs: path — the generated site configuration, default `mkdocs.yml`
F4: generator: enum — `zensical` (default) or `mkdocs`
F5: tiers: map — tier name → tier entry; the first tier is the default of every command
F6: tier.source: path — the tier's source folder
F7: tier.docs_prefix: path — the tier's folder inside the generated docs
F8: tier.collections: map — collection → `dir`, `file`, `heading`, `render`, `render_files`, `template`, `prefix`, `letters`, `view`
F9: tier.page_version_key: string — the narrative pages' version key
F10: tier.upstream: list — upstream tiers, a name or `{tier, repository, name}`
F11: tier.pages: enum — `plans` for a page-plan tier
F12: tier.options: keys — `narrative`, `joiner`, `id_pattern`, `ref_pattern`, `external_prefixes`, `tracked`, `tracked_binary`, `labels`, `render_retired`, `title`
F13: ledger: object — `dir`, `spec`, `spec_tier`, `collections`, `site`, `status_page`
R1: ledger records: → M-DOCS-5 (0..*) — the records in the ledger's `dir`
I1: The documents tool MUST resolve every location from this file, `.specitout/docs.json` at the project root.
