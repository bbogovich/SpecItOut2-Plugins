---
id: F-DOCS-12.CR-1
target: F-DOCS-12
kind: correction
version: 0.8.0
date: 2026-12-19
issue: "#6"
summary: "corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE"
from: 260ef7ff20f6
to: e7e7a26d2fd3
---

## Clauses

@ meta.source
- [SRC-24]
+ [SRC-24, SRC-25]
@ C6 edit
~ A generated site with a design tier renders mockitdown mockups in the named pack: its site configuration loads the mockitdown Markdown extension and fence, and its `requirements.txt` names the mockitdown package [-installed -]from [-a-]{+PyPI,+} [-source-]{+pinned+} [-given by-]{+to+} the [-environment-]{+minor+} [-variable-]{+version+} [-`MOCKITDOWN_SOURCE` (the developer's checkout locally, the public repository in the hosted Pages build),-]{+(`mockitdown[markdown]>=0.5,<0.6`),+} so no generated file holds a path of the developer's [-machine.-]{+machine and no environment variable is needed (SRC-25 corrects SRC-24 on this point).+}
@ AC4 edit
~ A first `requirements.txt` built for a site with a design tier contains the line [-`mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`-]{+`mockitdown[markdown]>=0.5,<0.6`+} and no absolute path.

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -11,3 +11,4 @@
 
-mockitdown is not on PyPI; the site installs it from a source the environment names (`MOCKITDOWN_SOURCE`), so
-the developer's checkout can be used locally while the generated files stay free of machine paths.
+mockitdown is on PyPI (0.1.0 to 0.5.0 when checked); the site installs it from there, pinned to the minor version
+(`mockitdown[markdown]>=0.5,<0.6`), so no source variable or machine path is involved. SRC-24 first assumed it was not on PyPI; the
+developer corrected that in SRC-25.
```
