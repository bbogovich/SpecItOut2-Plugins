---
id: R-LIFE-029
title: A new design tier names its mockup pack
status: active
version: 0.10.2
rev: 2
page: LIFE.1
slot: reqs
order: 29
hash: ba0a99b3f438
source: [F-DOCS-12, F-LIFE-1]
constrained_by: [A-LIFE-1, A-VIBE-1, A-LIFE-7]
requires: [R-LIFE-002, R-VIBE-003, R-DOCS-032]
refs: [R-DOCS-030]
---

C1: `sio init` and `vio init` MUST write `"mockups": {"pack": "<id>"}` into the design tier's `.specitout/docs.json` entry when they create a design tier, `<id>` being `--mockup-pack <id>` when given, else `base`; they MUST NOT write the pack into `.specitout/sdd.json`.
C2: `--mockup-pack` MUST be refused, before anything is written, without a design tier that this init creates (so with `--design no`, a kind without a UI, or `--design-repo`, which joins a design that names its own pack) and with an `<id>` that R-DOCS-030.C1 rejects.
C3: The Pages workflow `vio init` writes for a prototype with a design tier MUST install the site's `requirements.txt` as written and MUST NOT set any environment variable for the mockitdown source.
C4: `publish-pages`, when `requirements.txt` names `mockitdown` and the environment has no `mockitdown` package, MUST print with its install hint the line `mockitdown[markdown]>=0.5,<0.6` (or `pip install -r requirements.txt`), before it fails for a missing tool (the Zensical or the mkdocs one).
C5: The `sdd-init` and `vibe-init` skills MUST pass `--mockup-pack` when the developer names a pack, and otherwise leave the default.
