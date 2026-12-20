---
id: R-VAULT-016.CR-1
target: R-VAULT-016
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 41bca9faa032
to: 7acb0984f965
---

## Clauses

@ C7 edit
~ Capture MUST NOT infer keywords from the text: without `--keywords`, the tags that `KEYWORDS.md` declares MUST stand in and be reported in [-`keywordsDerived`,-]{+`keywordsDerived`; a capture that would be left without keywords,+} and a [-note-]{+`--keywords`+} [-left-]{+value+} [-without-]{+that+} [-keywords-]{+is an inventory project id,+} MUST [-carry-]{+be+} [-a-]{+refused+} [-`warning`-]{+with+} [-that-]{+exit+} [-it-]{+2 before anything+} is [-invisible-]{+written,+} [-to-]{+the+} [-every keyword-scoped query,-]{+latter+} naming [-`vg-]{+`--project+} [-meta <note> --add-keywords`.-]{+<id>`.+}
@ C8 edit
~ Without `--project`, capture MUST take the {+project its `--link` targets carry when one project is carried by most of them, else the +}working directory's project [-(R-VAULT-022)-]{+(R-VAULT-022),+} and report it in [-`projectInferred`;-]{+`projectInferred` with its `source` (`links` or `cwd`);+} `--project none` MUST mean no project; a capture made outside any registered project, below the home folder and outside the vault, MUST be tagged with the working folder's slug and record it as `origin`; an id the inventory does not define MUST be named in `projectWarning`.

## Files

```diff
--- /dev/null
+++ b/TC-7.md
@@ -0,0 +1,7 @@
+---
+id: TC-7
+title: Keywords required; project from links
+verifies: [C7, C8]
+---
+
+To be written by #41 in `runtime/tests/`: a capture without keywords and without declared tags exits 2 and writes nothing; `--keywords hackcad` exits 2 naming `--project hackcad`; from a working directory of project A, a capture linking two notes of project B reports `projectInferred: B` with `source: links`.
--- a/prose.md
+++ b/prose.md
@@ -6 +6,3 @@
 folder tag and the vocabulary-tag keywords are new.
+
+Captures without keywords, or with the project id given as a keyword, were invisible to scoped queries (VP-40, VP-27), and the working directory's project was given to notes about another subject (VP-32). Capture now refuses the first two and takes the project from the notes it links to first.
```
