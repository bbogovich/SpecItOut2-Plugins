---
id: R-DOCS-030.CR-1
target: R-DOCS-030
kind: correction
version: 0.9.1
date: 2026-12-20
issue: "#26"
summary: "as built (#26): coverage count leaves out the maturity and mockups lines; a mockups object without a pack names none"
from: a00be18613e0
to: 6819df1df538
---

## Clauses

@ C1 edit
~ The page-plan check MUST read the tier's mockup pack from its `.specitout/docs.json` entry as `"mockups": {"pack": "<id>"}`, and MUST report as an error a `mockups` value that is not an object or a `pack` that is not a non-empty string of lower-case letters, digits and [-hyphens.-]{+hyphens; a `mockups` object with no `pack` names none.+}

## Files

(none)
