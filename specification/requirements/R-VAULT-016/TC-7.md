---
id: TC-7
title: Keywords required; project from links
verifies: [C7, C8]
---

To be written by #41 in `runtime/tests/`: a capture without keywords and without declared tags exits 2 and writes nothing; `--keywords hackcad` exits 2 naming `--project hackcad`; from a working directory of project A, a capture linking two notes of project B reports `projectInferred: B` with `source: links`.
