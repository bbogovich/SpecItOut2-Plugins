---
title: "Architecture: Book references (sio-ref)"
spec_version: 0.2.0
status: draft
updated: 2026-11-29
page_id: ARCH.REF
---

# Architecture: Book references (sio-ref)

One module, A-REF-1: the `sio-ref` client in `runtime/specitout/ref/` with its PDF helper in
`SIO-Vault/native/ref-pdf/`. It stores books and sections (M-REF-1) in its own SQLite index and runs no model
while indexing (ADR-REF-1).

#### A-REF-1 — sio-ref library client

The book reference client shipped with SIO-Vault. It shares the configuration file (`ref` key) and the
launcher machinery with the vault, and nothing else.

**Level.** module · **Realizes.** F-REF-1, F-REF-2 · **Decisions.** ADR-REF-1

| | Statement |
|---|---|
| P1 | provides: `sio-ref <command>` (`python3 -m specitout.ref`) — `runtime/specitout/ref/cli.py` `main` |
| P2 | provides: `build`, `discover`, `search`, `catalog`, `toc`, `read`, `stats`, `export_work`, `import_summaries` (`library.py`) |
| P3 | provides: `read_epub` (`epub.py`) and `read_pdf`, `entries_from` (`pdf.py`) |
| P4 | provides: the PDF helper `SIO-Vault/native/ref-pdf/main.swift` (PDFKit), built by `SIO-Vault/scripts/setup_ref.sh` |
| D1 | owns: M-REF-1 (`~/.specitout/ref.sqlite`) |
| K1 | `sio-ref` MUST use only the Python standard library; PDFs are read through the helper process. |
| K2 | No model MUST run while the library is indexed. |

## Stored entities

#### M-REF-1 — Book and section

The reference index (`~/.specitout/ref.sqlite`): books, their sections, and the FTS5 tables over both.

| | Statement |
|---|---|
| F1 | book.key: string · key — slug of the file name, unique |
| F2 | book.title, author, category: string — from the package document or file name; category is the top-level folder |
| F3 | book.path: string · unique; format: epub&#124;pdf; other_formats: list |
| F4 | book.sections, tokens, pages, outline, size, mtime, indexed, error — counts, the file's state and a failure |
| F5 | section.book_id · key, ord · key — the section's position in its book |
| F6 | section.depth, parent, title, chain, page, tokens, total_tokens, text, summary |
| R1 | sections: book → section (0..*) |
| I1 | A section's id MUST be `<book key>/<ord>`. |
| I2 | `total_tokens` MUST equal the section's tokens plus those of every descendant. |

## Decisions

#### ADR-REF-1 — No model runs when the library is indexed

**Context.** Books come with a structure their authors made: a table of contents. A reasoning agent can browse it.

**Decision.** A two-level, model-free index: catalog, then contents, with full text per section.

**Consequences.** Search is literal; the agent compensates by browsing the catalog and contents.

**Constrains.** A-REF-1

| | Statement |
|---|---|
| D1 | No model runs when the library is indexed: the build stores each book's own table of contents and section text, and the session agent reads the catalog or a table of contents and picks sections. |
| D2 | A search returns only sections holding every term; the any-term fallback is opt-in (`--loose`). |
| O1 | rejected: embedding every section — hours of model time for a library of a few hundred books, for a gain unmeasured on book questions |
| O2 | rejected: an any-term fallback by default — on 120 project-work queries, 70 fell back to it and none of those answers helped |
| C1 | consequence: a build of the whole library takes about a minute and needs no model; summaries are an optional, separately generated column. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
