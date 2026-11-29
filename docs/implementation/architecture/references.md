---
title: "Book references (sio-ref)"
impl_version: 0.2.0
status: draft
updated: 2026-11-29
page_id: IMPL.REF
---

# Book references (sio-ref)

Realizes **A-REF-1** and **M-REF-1**; implements R-REF-001 – R-REF-005. Sources are in
`runtime/specitout/ref/` (package `specitout.ref`, standard library only), with the PDF helper in
`SIO-Vault/native/ref-pdf/main.swift` and the launcher `SIO-Vault/bin/sio-ref`.

## Modules

| Module | Responsibility |
|---|---|
| `cli.py`, `__main__.py` | `argparse` subcommands; `_out` prints one JSON object and exits 1 on `error` |
| `library.py` | configuration (`ref` key), schema, discovery, build, search, catalog, toc, read, stats, summaries |
| `epub.py` | EPUB package, NCX or navigation document, spine text stream, entry spans |
| `pdf.py` | runs `ref-pdf`, turns outline and page text into entries, eight-page windows without an outline |
| `SIO-Vault/native/ref-pdf/main.swift` | PDFKit: outline (title, depth, page) and page text as JSON |
| `SIO-Vault/scripts/setup_ref.sh` | builds `ref-pdf` with `swiftc` into `~/.specitout/bin` |

## Key symbols

| Symbol | Notes |
|---|---|
| `discover(root, exclude)` | one entry per file name per folder, EPUB preferred; category = top-level folder |
| `build(db, root, only, limit, force)` | size + mtime check, per-book transaction, failures recorded, removal on a whole run |
| `_insert_sections` | parent stack by depth, `chain`, own and total tokens, `section_fts` and `book_fts` rows |
| `search(db, q, book, category, limit, loose)` | `SIO_REF_RANK` v1 (all, then any only with `--loose`) or v2 (pairs, book prior 4.0) |
| `toc`, `read`, `catalog`, `stats` | read-only queries; `read` fences text in `[REF-START …]` |
| `export_work`, `import_summaries` | the optional summary column |
| `read_epub`, `entries_from` | the two format readers (R-REF-002) |

## Data flow

```mermaid
flowchart LR
  LIB[(library folder: EPUB, PDF)] --> D[discover]
  D --> E[epub.read_epub]
  D --> P[pdf.read_pdf]
  P <-->|JSON| H[ref-pdf helper]
  E --> B[build: _insert_sections]
  P --> B
  B --> IX[(~/.specitout/ref.sqlite)]
  IX --> S[search / catalog / toc / read]
  S --> A[agent]
  IX --> X[export-summaries] --> M[local model, elsewhere] --> I[import-summaries] --> IX
```

## Configuration and files

`ref` in `~/.claude/specitout.json` (or `VG_CONFIG`): `root`, `exclude` (top-level folders), `db`;
`SIO_REF_ROOT`, `SIO_REF_DB`, `SIO_REF_PDF` and `SIO_REF_RANK` override. It writes only the index
(`~/.specitout/ref.sqlite` by default) and, for `export-summaries`, the file named by `--out`.

## Error handling

A book that fails to read is stored with its `error` and listed in the build's `failed`; a read command on a
missing index and unknown books or sections return `{"error": …}` with exit 1; `argparse` usage errors exit 2.

## Tests

`runtime/tests/test_ref.py`: `TestEpub`, `TestPdfEntries` and `TestLibrary` on generated EPUB fixtures; the
PDF helper itself and the CLI's exit codes have no automated test.

## Known debt

- `sio-ref` exits 1 on an error result where `sio-vault` exits 2.
- The PDF helper is macOS only; on another system PDF-only titles are recorded as failed.
- `export-summaries --book` with an unknown book silently exports nothing.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
