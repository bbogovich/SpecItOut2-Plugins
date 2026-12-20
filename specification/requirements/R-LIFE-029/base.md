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
<!-- file: TC-1.md -->
---
id: TC-1
title: Init writes the pack
verifies: [C1, C2]
---

`SpecItOut/tests/test_init_design.py`: `sio init … --design yes --apply` writes `"mockups": {"pack": "base"}` in the design tier entry and no `mockups` in `sdd.json`; with `--mockup-pack fluent`, `fluent`; `--mockup-pack fluent --design no` and `--mockup-pack "Bad Pack"` are refused with nothing written. `VibeItOut/tests/test_vibe.py`: the same for `vio init --layout prototype`, and `sio-docs check` passes in the new docs worktree.
<!-- file: TC-2.md -->
---
id: TC-2
title: Pages workflow and publish hint
verifies: [C3, C4]
---

`VibeItOut/tests/test_vibe.py`: the `pages.yml` of a prototype with a design tier sets `MOCKITDOWN_SOURCE: git+https://github.com/bbogovich/mockitdown@main#subdirectory=python` on the install step, and one without a design tier does not mention it. `SpecItOut/tests/test_launchers.py` (or a new shell test): `publish_pages.sh` in a site whose `requirements.txt` names mockitdown, with `MOCKITDOWN_SOURCE` unset and no zensical, prints the `MOCKITDOWN_SOURCE` hint.
<!-- file: TC-3.md -->
---
id: TC-3
title: Skills pass the pack
verifies: [C5]
---

`./build.sh`: the generated `sdd-init` and `vibe-init` skills name `--mockup-pack` and stay within their word budgets (R-VIBE-024 TC-1).
<!-- file: prose.md -->
The pack belongs to the design tier's configuration, not the manifest (decision 3 on issue #6), so the tier
carries it wherever it lives, including a design repository shared by several products. `base` is
mockitdown's own default pack, neutral between platforms; a project picks a framework pack (`swiftui`,
`fluent`, `material`, …) at init or later with `vio-docs mockups pack`. A new tier has no screens, so naming
a pack at init never fails a check.

The hosted Pages build has no checkout of mockitdown, so its workflow names the public repository; this is the
documented default of `MOCKITDOWN_SOURCE`. Locally the developer sets it to his checkout.
