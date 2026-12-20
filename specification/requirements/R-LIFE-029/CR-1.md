---
id: R-LIFE-029.CR-1
target: R-LIFE-029
kind: correction
version: 0.9.0
date: 2026-12-19
issue: "#6"
summary: "corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE"
from: 6a6f7d4fcea4
to: 93d6c449089e
---

## Clauses

@ C3 edit
~ The Pages workflow `vio init` writes for a prototype with a design tier MUST {+install the site's `requirements.txt` as written and MUST NOT +}set [-the-]{+any+} environment variable [-`MOCKITDOWN_SOURCE`-]{+for+} [-to-]{+the+} [-`git+https://github.com/bbogovich/mockitdown@main#subdirectory=python`-]{+mockitdown+} [-on its install step.-]{+source.+}
@ C4 edit
~ `publish-pages`, when `requirements.txt` names `mockitdown` and [-`MOCKITDOWN_SOURCE`-]{+the+} [-is-]{+environment+} [-unset,-]{+has no `mockitdown` package,+} MUST print with its install hint [-that -]the [-variable-]{+line+} [-names-]{+`mockitdown[markdown]>=0.5,<0.6`+} [-the-]{+(or+} [-mockitdown-]{+`pip+} [-source-]{+install+} [-(`file://<your-]{+-r+} [-checkout>/python`),-]{+requirements.txt`),+} before it fails for a missing tool.

## Files

```diff
--- a/TC-2.md
+++ b/TC-2.md
@@ -6,2 +6,2 @@
 
-`VibeItOut/tests/test_vibe.py`: the `pages.yml` of a prototype with a design tier sets `MOCKITDOWN_SOURCE: git+https://github.com/bbogovich/mockitdown@main#subdirectory=python` on the install step, and one without a design tier does not mention it. `SpecItOut/tests/test_launchers.py` (or a new shell test): `publish_pages.sh` in a site whose `requirements.txt` names mockitdown, with `MOCKITDOWN_SOURCE` unset and no zensical, prints the `MOCKITDOWN_SOURCE` hint.
+`VibeItOut/tests/test_vibe.py`: the `pages.yml` of a prototype with a design tier installs `requirements.txt` as written and mentions no `MOCKITDOWN_SOURCE` or mockitdown source URL, and one without a design tier does not mention mockitdown. `SpecItOut/tests/test_launchers.py` (or a new shell test): `publish_pages.sh` in a site whose `requirements.txt` names mockitdown, with no mockitdown package and no zensical in the environment, prints the line `mockitdown[markdown]>=0.5,<0.6` in its hint.
--- a/prose.md
+++ b/prose.md
@@ -6,3 +6,3 @@
 
-The hosted Pages build has no checkout of mockitdown, so its workflow names the public repository; this is the
-documented default of `MOCKITDOWN_SOURCE`. Locally the developer sets it to his checkout.
+The hosted Pages build installs the site's `requirements.txt`, which names mockitdown from PyPI
+(`mockitdown[markdown]>=0.5,<0.6`, R-DOCS-032), so the workflow needs no source variable (SRC-25 corrected the first decision, which had one).
```
