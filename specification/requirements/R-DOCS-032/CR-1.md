---
id: R-DOCS-032.CR-1
target: R-DOCS-032
kind: correction
version: 0.9.0
date: 2026-12-19
issue: "#6"
summary: "corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE"
from: d503487cf757
to: 88d853081760
---

## Clauses

@ C3 replace
- The first `requirements.txt` written for such a site MUST end with the comment line `# mockitdown is not on PyPI: set MOCKITDOWN_SOURCE to a pip URL for it — file://<your checkout>/python, or git+https://github.com/bbogovich/mockitdown@main#subdirectory=python (policy docs-sites)` and the line `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`.
+ The first `requirements.txt` written for such a site MUST contain the line `mockitdown[markdown]>=0.5,<0.6` (mockitdown from PyPI, pinned to the minor version).
@ C4 edit
~ For such a site whose existing `requirements.txt` names no `mockitdown`, `build` MUST NOT change it (R-DOCS-013.C4) and `coverage` MUST warn `requirements.txt does not name mockitdown: add the line [-mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}-]{+mockitdown[markdown]>=0.5,<0.6+} (policy docs-sites)`.
@ C5 edit
~ No file `build` or `init` generates MUST contain an absolute path of the machine it runs [-on, nor the value of `MOCKITDOWN_SOURCE`; only pip reads the variable, when it installs the requirements.-]{+on.+}

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -6,2 +6,2 @@
 
-`SpecItOut/tests/test_design_tier.py`: the first `requirements.txt` of a design-tier site ends with the comment and `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`; with `MOCKITDOWN_SOURCE=file:///tmp/x/python` and `HOME` set in the environment of `build`, neither value nor the project's absolute path appears in `mkdocs.yml`, `requirements.txt` or any other generated file; an existing `requirements.txt` without mockitdown is left byte-for-byte unchanged and `coverage` prints the warning of C4.
+`SpecItOut/tests/test_design_tier.py`: the first `requirements.txt` of a design-tier site contains the line `mockitdown[markdown]>=0.5,<0.6`; with `HOME` set in the environment of `build`, neither it nor the project's absolute path appears in `mkdocs.yml`, `requirements.txt` or any other generated file; an existing `requirements.txt` without mockitdown is left byte-for-byte unchanged and `coverage` prints the warning of C4.
--- a/TC-M1.md
+++ b/TC-M1.md
@@ -2,3 +2,3 @@
 id: TC-M1
-title: pip installs from the checkout
+title: pip installs from PyPI
 verifies: [C3]
@@ -6,2 +6,2 @@
 
-Manual: in a scratch virtual environment, `MOCKITDOWN_SOURCE=file://<mockitdown checkout>/python pip install -r requirements.txt` installs mockitdown with the `markdown` extra, and `zensical build` renders a screen's mockup in the tier's pack.
+Manual: in a scratch virtual environment with network access, `pip install -r requirements.txt` installs mockitdown 0.5.x with the `markdown` extra from PyPI, and `zensical build` renders a screen's mockup in the tier's pack.
--- a/prose.md
+++ b/prose.md
@@ -6,8 +6,5 @@
 
-mockitdown is the developer's MIT project and is not on PyPI; the developer decided sites install it from his
-checkout. The plugins repository and the projects it generates are public, so the checkout's path cannot be
-written into them. pip expands `${NAME}` in a requirements file from the environment, so the file names the
-variable and each machine supplies the source: `MOCKITDOWN_SOURCE=file:///…/mockitdown/python` on the
-developer's machine, the public repository in the hosted Pages build (R-LIFE-029). The same mechanism is how
-templates already keep machine values out of generated files (`{{env}}_PORT` in the service templates).
+mockitdown is the developer's MIT project and is on PyPI (0.1.0 to 0.5.0 when checked), so the site names it like any
+package, pinned to the minor version: `mockitdown[markdown]>=0.5,<0.6`. The first decision on issue #6 assumed it was not on PyPI and used a
+source variable and the developer's checkout; the developer corrected that (SRC-25). The line holds no machine path.
 
```
