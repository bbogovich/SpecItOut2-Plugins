---
id: R-LIFE-030.CR-1
target: R-LIFE-030
kind: correction
version: 0.9.0
date: 2026-12-19
issue: "#6"
summary: "corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE"
from: 66da4ebd52bf
to: 53823e681a4d
---

## Clauses

@ C1 edit
~ The shared policy `design-format` MUST say that every screen and dialog has a mockup (a `.mockitdown` file drawn in the pack the design tier's `.specitout/docs.json` names under `mockups.pack`, or an image for a screenshot or an imported design) or the exemption `mockup: none — <reason>`, that a screen with neither fails `check` once the pack is named and refuses `ready` and the queue for issues citing it, and how an existing tier migrates (`sio-docs mockups`, `mockups exempt --missing`, `mockups pack`); it MUST NOT say [-`pip-]{+that+} [-install-]{+mockitdown+} [-mockitdown`.-]{+is not on PyPI.+}
@ C3 edit
~ The shared policy `docs-sites` MUST say that a site with a design tier loads the mockitdown extension in its generated configuration and names [-`mockitdown[markdown]-]{+`mockitdown[markdown]>=0.5,<0.6`+} [-@-]{+(from+} [-${MOCKITDOWN_SOURCE}`-]{+PyPI, pinned to the minor version)+} in `requirements.txt`,[- that `MOCKITDOWN_SOURCE` is a pip URL (`file://<checkout>/python` locally; the public repository in the hosted build),-] and that no generated file holds a machine path.

## Files

```diff
--- a/TC-1.md
+++ b/TC-1.md
@@ -6,2 +6,2 @@
 
-`SpecItOut/tests/test_policy_guard.py` (or a new policy test): the built `design-format` policy names `mockup: none —`, `mockups.pack`, `mockups exempt --missing` and the refusal at `ready`, lists the missing mockup under its checks, and does not contain `pip install mockitdown`; the built `docs-sites` policy names `MOCKITDOWN_SOURCE` and `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`; the policy audit of `./build.sh` passes.
+`SpecItOut/tests/test_policy_guard.py` (or a new policy test): the built `design-format` policy names `mockup: none —`, `mockups.pack`, `mockups exempt --missing` and the refusal at `ready`, lists the missing mockup under its checks, and does not say mockitdown is not on PyPI; the built `docs-sites` policy names `mockitdown[markdown]>=0.5,<0.6` and no `MOCKITDOWN_SOURCE`; the policy audit of `./build.sh` passes.
--- a/prose.md
+++ b/prose.md
@@ -5,2 +5,2 @@
 
-`design-format` also told readers to `pip install mockitdown`, which fails: the package is not on PyPI.
+`design-format` also told readers to `pip install mockitdown`, which was thought to fail. The package is on PyPI (SRC-25); the policy now says what `requirements.txt` names, and never that the package is unavailable.
```
