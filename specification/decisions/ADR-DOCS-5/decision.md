---
id: ADR-DOCS-5
title: Zensical builds the generated mkdocs.yml
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: decisions
order: 5
hash: 7b02edd0a31b
reverse_engineered: true
---

D1: Sites are built with Zensical by default, reading the `mkdocs.yml` that `build` generates from `site.yml`; a project may keep MkDocs with `"generator": "mkdocs"`.
O1: rejected: generating a Zensical-only configuration — existing MkDocs configurations and their Markdown extensions keep working unchanged.
C1: Only the plugins Zensical replaces run; any other plugin is flagged by a TODO line in the first `requirements.txt`.
