---
id: R-LIFE-029
title: A new design tier names its mockup pack
status: active
version: 0.8.0
rev: 0
page: LIFE.1
slot: reqs
order: 29
hash: 6a6f7d4fcea4
source: [F-DOCS-12, F-LIFE-1]
constrained_by: [A-LIFE-1, A-VIBE-1, A-LIFE-7]
requires: [R-LIFE-002, R-VIBE-003, R-DOCS-032]
---

C1: `sio init` and `vio init` MUST write `"mockups": {"pack": "<id>"}` into the design tier's `.specitout/docs.json` entry when they create a design tier, `<id>` being `--mockup-pack <id>` when given, else `base`; they MUST NOT write the pack into `.specitout/sdd.json`.
C2: `--mockup-pack` MUST be refused without a design tier and with an `<id>` that R-DOCS-030.C1 rejects.
C3: The Pages workflow `vio init` writes for a prototype with a design tier MUST set the environment variable `MOCKITDOWN_SOURCE` to `git+https://github.com/bbogovich/mockitdown@main#subdirectory=python` on its install step.
C4: `publish-pages`, when `requirements.txt` names `mockitdown` and `MOCKITDOWN_SOURCE` is unset, MUST print with its install hint that the variable names the mockitdown source (`file://<your checkout>/python`), before it fails for a missing tool.
C5: The `sdd-init` and `vibe-init` skills MUST pass `--mockup-pack` when the developer names a pack, and otherwise leave the default.
