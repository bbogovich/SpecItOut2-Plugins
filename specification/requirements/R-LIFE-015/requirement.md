---
id: R-LIFE-015
title: Document text extraction and assets
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-6, SRC-18]
requires: [R-LIFE-014]
reverse_engineered: true
hash: f6d064a13e1f
---

C1: Extraction MUST return `.md`, `.markdown` and `.txt` files as they are.
C2: For `.html` and `.htm`, extraction MUST drop `script` and `style` elements, turn closing block tags and `<br>` into line breaks, strip the remaining tags and unescape entities.
C3: For `.docx`, extraction MUST return the paragraphs of `word/document.xml`, a `Heading<n>` or `Title` paragraph prefixed with `n + 1` `#` characters.
C4: For `.pptx`, extraction MUST return each slide in number order under `## Slide <n>`, followed by `Images: …` for its media and `Notes: …` for its speaker notes.
C5: For `.xlsx`, extraction MUST return each sheet as `## Sheet <name>` and a Markdown table, shared strings resolved and cached formula values used.
C6: An `.svg` MUST be kept as an image asset, and its `title`, `desc` and `text` content added below the asset note.
C7: A file with no extractor (PDF, images, others) MUST be copied to `assets/SRC-<n><ext>` with a note naming it as an image (cite regions as `SRC-<n>#<what it shows>`) or a document (cite pages as `SRC-<n>#p<n>`).
C8: Images embedded in a DOCX, PPTX or XLSX (`media/` entries in an image format, SVG, EMF or WMF) MUST be copied to `assets/SRC-<n>/` and listed in the source as `Embedded images (assets/SRC-<n>/): …`.
C9: An Apple Pages, Keynote or Numbers document MUST keep its embedded preview (PDF, JPEG or PNG) in `assets/SRC-<n>/`; with `--convert` on macOS it MUST first try to export a PDF through the app.
C10: An iWork source's note MUST name what was kept and, unless a single PDF was kept, ask for a PDF or DOCX export or a rerun with `--convert`.
