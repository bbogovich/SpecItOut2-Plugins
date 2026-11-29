---
id: TC-2
title: Other formats
verifies: [C1, C2, C4, C5, C6, C9, C10]
---

No automated test yet. Ingest a small HTML page with a `<script>`, a PPTX with notes on slide 2, an XLSX with a
shared string and a formula, an SVG with a `<title>`, and a `.key` package with `QuickLook/Preview.pdf`; check the
script text is absent, `## Slide 2` and `Notes:` appear, the table has the shared string and the cached value, the
SVG is under `assets/` with its title in the record, and the Keynote preview is under `assets/SRC-<n>/`.
