---
id: R-DOCS-024.CR-1
target: R-DOCS-024
kind: correction
version: 0.9.1
date: 2026-12-20
issue: "#26"
summary: "as built (#26): coverage count leaves out the maturity and mockups lines; a mockups object without a pack names none"
from: 0478462f61f2
to: 2a3e99652da4
---

## Clauses

@ C8 edit
~ `coverage` MUST print `  warn [<tier>] <warning>` per warning and `<tier>: <n> coverage warning(s), <m> error(s) (sio-docs [-check)`.-]{+check)`, `<n>` not counting the `maturity:` and `mockups:` lines.+}

## Files

(none)
