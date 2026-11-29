---
id: R-REF-002
title: Sections from EPUB and PDF books
status: active
version: 0.2.0
rev: 0
page: REF.1
slot: reqs
order: 2
source: [F-REF-1]
constrained_by: [A-REF-1]
reverse_engineered: true
hash: 2d66f5c1d49c
---

C1: An EPUB MUST be read with the standard library: its title and first creator from the package document, its table of contents from the NCX file (or, without one, the EPUB 3 navigation document), and its spine documents, in order, as one text stream.
C2: An EPUB entry's own text MUST run from its anchor's position (its file's start when the anchor is missing) to the next entry's position; of several entries at one position the last MUST own the text; text before the first entry MUST be dropped; an EPUB without a table of contents MUST become one entry.
C3: An EPUB that carries `META-INF/encryption.xml` MUST be refused as encrypted.
C4: A PDF MUST be read through the `ref-pdf` helper (`SIO_REF_PDF`, else `~/.specitout/bin/ref-pdf`; timeout 300 seconds), which prints `{"pages", "outline": [{title, depth, page}], "text": [page text…]}` or `{"error": …}` with exit 1; a missing helper MUST fail that book with a message naming `SIO-Vault/scripts/setup_ref.sh`.
C5: A PDF outline entry's text MUST run from its page to the page before the next entry that starts on a later page (an entry sharing its start page with the next has no text of its own), with a `Front matter` entry for the pages before the first entry; a PDF without an outline MUST be split into sections of eight pages titled `Pages <a>-<b>`.
C6: A PDF without a text layer MUST fail with `no text layer (needs OCR)`.
C7: Each section MUST store its depth, parent, title, its chain of titles (`A > B > C`), its page (PDF), its own token estimate (characters ÷ 4, rounded up) and the total including its subsections.
