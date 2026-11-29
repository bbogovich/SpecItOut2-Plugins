---
id: F-DOCS-11
title: Reading a specification or implementation site through the client
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 11
hash: 01ccb1678079
source: [SRC-3, SRC-7, SRC-17]
reverse_engineered: true
---

G1: An agent in an implementation project needs one requirement, one page section, or the pages changed between two versions of a specification, without loading the whole specification or checking out another branch.
C1: `sio spec` reads a compiled specification site: its version, the pages changed between two versions with their revision rows, the page list with requirement IDs, one page or section, one requirement, and a text search.
C2: A project declares reference specifications under `references` in `.specitout/sdd.json`, read by alias as `<Name>:<R-ID>` or with `--ref <Name>`.
C3: `sio docs page` returns one page of an implementation site, or one section of it, from the project's `docs` branch without a checkout.
C4: Every answer is one JSON document; an error is `{"error": "…"}` with a non-zero exit.
AC1: `sio spec changes 1.9.0 1.10.0` lists only the 1.10.0 change set and the pages it touched.
AC2: `sio docs page guide.md --section Install` returns that section from the `docs` branch whatever branch is checked out, with the commit it was read from.
