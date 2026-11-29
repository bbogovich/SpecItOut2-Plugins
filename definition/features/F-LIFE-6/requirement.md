---
id: F-LIFE-6
title: Record and ingest source documents
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-6, SRC-5, SRC-1, SRC-18]
reverse_engineered: true
hash: 3ad1707681c2
---

G1: Source documents sit outside the process, so nothing records which statement in which document a feature came from.
C1: An agent records a verbatim source (a prompt, a request) as `SRC-n` (`sio source add`).
C2: An agent ingests documents as one batch `ING-n` with one `SRC-n` per document (`sio source ingest`).
C3: Text is extracted from Markdown, text, HTML, DOCX, PPTX (with speaker notes), XLSX (sheets as tables) and SVG; embedded Office images are copied out.
C4: PDFs, images and other formats are kept as assets the agent reads itself, with the citation form to use.
C5: An Apple Pages, Keynote or Numbers file keeps its preview, or is exported to PDF through the app with `--convert`.
C6: A design repository ingests into its own sources (`--tier design`).
AC1: Ingesting a DOCX and a PNG creates `ING-1` listing two sources, the first with the document's text quoted and the second kept as `assets/SRC-2.png`.
AC2: Every line of a source record's body is a Markdown quote.
