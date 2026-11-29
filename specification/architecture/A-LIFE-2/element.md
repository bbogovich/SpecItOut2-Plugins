---
id: A-LIFE-2
title: Template engine and catalogue
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-2]
reverse_engineered: true
hash: 2a7c81f644ab
---

P1: provides: `sio templates list|show|match` (`shared/scripts/templates.py`)
P2: provides: `catalogue`, `context`, `fill`, `render`, `merge`, `merge_lines`, `gitignore`, `settings` and `match` to the lifecycle CLI
P3: provides: the catalogue `shared/templates/implementation/<id>/` (`template.json` and `files/`), `common/` added to every project and `docs-site/` for the implementation site
D1: data owned: M-LIFE-5
K1: A template MUST be data only: metadata and files with `{{placeholders}}`; adding one MUST need no code change.
K2: The template engine MUST use the Python standard library only.
