---
id: R-DOCS-028
title: Docs-page client (sio docs page)
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 28
hash: 3dad2e53fa24
source: [F-DOCS-11]
constrained_by: [A-DOCS-7]
reverse_engineered: true
---

C1: `sio docs page PAGE` MUST refuse a PAGE that is empty, absolute, contains a backslash, `..` as a segment or `#`.
C2: `sio docs page` MUST read at the commit named by `--ref`, else the local `docs` branch, else `origin/docs`, failing with `<ref> is not a commit in <repo>: …` or `<repo> has no 'docs' branch (local or origin): …`.
C3: `sio docs page` MUST read the blob `<commit>:docs/<PAGE>` through git without a checkout and without reading any other page, failing with `no page <PAGE> in docs/ at <ref> (<short commit>)` when it is not a file.
C4: With `--section H`, `sio docs page` MUST return from the heading whose text equals H — ignoring case, backticks, leading `#` and runs of spaces, and headings inside fenced code — up to the next heading at its level or above, failing with `no section <H> on <PAGE> at <ref> (<short commit>)` when there is none.
C5: `sio docs page` MUST return `project`, `page`, `ref`, `docs_commit` (the full commit), `title` (front-matter `title`, else the first level-one heading) and `content`, with `section` when one was asked for.
