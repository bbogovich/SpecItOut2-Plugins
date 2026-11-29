---
title: "Book references (sio-ref)"
spec_version: 0.2.0
status: draft
updated: 2026-11-29
page_id: REF.1
---

# Book references (sio-ref)

What `sio-ref` does: building the reference index from the library folder (R-REF-001), reading EPUB and PDF
books into sections (R-REF-002), searching sections (R-REF-003), browsing and reading them, with the policy
passage that tells agents when to (R-REF-004), and the output contract, statistics and optional summaries
(R-REF-005). Its single module is A-REF-1 on the [architecture page](architecture/references.md).

### R-REF-001 — Building the library index

The build is deterministic and runs no model: a library of a few hundred books builds in under a minute. One
bad book (encrypted, scanned without text, a missing helper) is recorded and skipped.

---

### R-REF-002 — Sections from EPUB and PDF books

A book's own table of contents is the index: an entry's text is exactly the span it heads. PDFs come through a
small PDFKit helper, an operating-system framework, so the Python side stays on the standard library.

---

### R-REF-003 — Searching sections

**Requires:** R-REF-001

The any-term fallback is off by default because it was measured: on 120 project-work queries, 70 fell back to
any term and none of those answers helped. An empty answer with a hint is more useful than noise.

---

### R-REF-004 — Catalog, contents and reading

**Requires:** R-REF-001

The session agent is the reasoning model: it browses the catalog or a table of contents and reads whole
sections, paging long ones, instead of trusting a ranked snippet.

---

### R-REF-005 — Output, statistics and summaries

Summaries are optional: a local model writes them elsewhere from the exported work file, and the import
fills the one column the build leaves empty.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
