---
id: A-LIFE-7
title: Pages publisher
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-11]
reverse_engineered: true
hash: 93f362c28348
---

P1: provides: `SpecItOut/scripts/publish_pages.sh`, run by the `publish-pages` skill
U1: uses Zensical or MkDocs from the project's `.venv` or the PATH, and git
K1: The pages publisher MUST NOT change the working tree or the source branch.
