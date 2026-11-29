---
id: F-REF-1
title: An index of the developer's book library
status: active
version: 0.2.0
rev: 0
page: FEAT.REF
slot: features
order: 11
source: [SRC-13]
reverse_engineered: true
hash: 814cf86be14b
---

G1: General techniques, patterns and language concepts are better answered from the developer's own book library than from memory or the web, but books are too long to read whole.
C1: `sio-ref build` indexes every EPUB and PDF under the configured library folder into a catalog of books and a table of contents per book, with each section's own text.
C2: A rebuild re-reads only books whose file changed, and drops books that left the library.
C3: A book that cannot be read is recorded as failed and never stops the build.
C4: An EPUB needs nothing beyond Python; a PDF needs the `ref-pdf` helper built by `SIO-Vault/scripts/setup_ref.sh` (macOS, PDFKit).
C5: Section summaries can be written elsewhere, by a local model, and imported; no model runs during the build.
AC1: `sio-ref build` with no library folder configured says where to set it.
AC2: A second build with no file changed reports every book as unchanged.
AC3: `sio-ref stats` reports the books, sections, tokens, failed books and summaries.
