---
id: R-DOCS-032.CR-2
target: R-DOCS-032
kind: correction
version: 0.9.3
date: 2026-12-20
issue: "#28"
summary: "as built (#28): inline markdown_extensions are left as written and coverage says to add the extension and fence by hand (C7)"
from: 88d853081760
to: 7bc438055a72
---

## Clauses

@ C7 insert after C6
+ When the site file writes `markdown_extensions` or the options of `pymdownx.superfences` inline, `build` MUST leave the site file as written and `coverage` MUST warn `site.yml: cannot add the mockitdown extension and fence (markdown_extensions or pymdownx.superfences written inline): add them by hand (policy docs-sites)`.

## Files

```diff
--- a/TC-1.md
+++ b/TC-1.md
@@ -3,5 +3,5 @@
 title: The extension and fence in mkdocs.yml
-verifies: [C1, C2, C6]
+verifies: [C1, C2, C6, C7]
 ---
 
-`SpecItOut/tests/test_design_tier.py`: building a project with a design tier naming `swiftui` gives an `mkdocs.yml` with `- mockitdown:` and `default_pack: swiftui`, and a `mockitdown` entry beside the existing `mermaid` fence; with no pack, `default_pack: base`; a `site.yml` that configures mockitdown itself (`default_pack: fluent`) is copied as written and `coverage` warns about the difference; a project without a design tier has no `mockitdown` in `mkdocs.yml`.
+`SpecItOut/tests/test_design_tier.py`: building a project with a design tier naming `swiftui` gives an `mkdocs.yml` with `- mockitdown:` and `default_pack: swiftui`, and a `mockitdown` entry beside the existing `mermaid` fence; with no pack, `default_pack: base`; a `site.yml` that configures mockitdown itself (`default_pack: fluent`) is copied as written and `coverage` warns about the difference; a project without a design tier has no `mockitdown` in `mkdocs.yml`. A `site.yml` with `markdown_extensions: [admonition, pymdownx.superfences]` is left as written and `coverage` warns to add them by hand.
--- a/prose.md
+++ b/prose.md
@@ -11 +11,3 @@
 `requirements.txt` is never overwritten once written, so an existing site is told what line to add.
+
+The extension and fence are added by editing the site file's lines, so comments and every other setting stay as written. A file whose extensions are written as an inline list is not edited (C7): the developer adds the two entries.
```
