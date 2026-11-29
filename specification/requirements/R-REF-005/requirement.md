---
id: R-REF-005
title: Output, statistics and summaries
status: active
version: 0.2.0
rev: 0
page: REF.1
slot: reqs
order: 5
source: [F-REF-1, F-REF-2]
constrained_by: [A-REF-1]
reverse_engineered: true
hash: 20479ef06043
---

C1: Every `sio-ref` command MUST print one JSON object on stdout; a result carrying `error` MUST exit 1, and a usage error MUST exit 2.
C2: A command other than `build` and `import-summaries` MUST open the index read-only, and a missing index MUST be the error `no reference index at <path>; run `sio-ref build``.
C3: `sio-ref stats` MUST return `root`, `built`, `books`, `sections`, `tokens`, `epub`, `pdf`, `pdf_without_outline`, `failed` and `summaries`.
C4: `sio-ref export-summaries --out FILE [--book B]` MUST write one JSON line `{id, book, section, text}` (the text at most 12,000 characters) for each section of at least 150 tokens without a summary, and return the file and the count.
C5: `sio-ref import-summaries FILE` MUST set each line's `summary` (whitespace collapsed, at most 600 characters) on the section its `id` names, skip a malformed line, and return `{imported, skipped}`.
C6: The `sio-ref` launcher MUST run the bundled `specitout.ref` package as the vault launchers do (R-VAULT-003).
