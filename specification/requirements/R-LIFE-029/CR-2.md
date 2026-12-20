---
id: R-LIFE-029.CR-2
target: R-LIFE-029
kind: correction
version: 0.10.2
date: 2026-12-20
issue: 30
summary: "as built (#30): --mockup-pack is also refused with --design-repo; the hint is printed before either missing-tool failure"
from: 93d6c449089e
to: ba0a99b3f438
---

## Clauses

@ C2 replace
- `--mockup-pack` MUST be refused without a design tier and with an `<id>` that R-DOCS-030.C1 rejects.
+ `--mockup-pack` MUST be refused, before anything is written, without a design tier that this init creates (so with `--design no`, a kind without a UI, or `--design-repo`, which joins a design that names its own pack) and with an `<id>` that R-DOCS-030.C1 rejects.
@ C4 edit
~ `publish-pages`, when `requirements.txt` names `mockitdown` and the environment has no `mockitdown` package, MUST print with its install hint the line `mockitdown[markdown]>=0.5,<0.6` (or `pip install -r requirements.txt`), before it fails for a missing [-tool.-]{+tool (the Zensical or the mkdocs one).+}

## Files

(none)
