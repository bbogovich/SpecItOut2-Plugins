---
id: R-DOCS-031
title: "Design tier: the mockups command"
status: active
version: 0.8.0
rev: 0
page: DOCS.1
slot: reqs
order: 31
hash: c54d9cca12b9
source: [F-DOCS-12]
constrained_by: [A-DOCS-1, A-DOCS-5]
requires: [R-DOCS-030]
---

C1: `sio-docs mockups [--tier <tier>]` MUST print one JSON document for the design tier (default: the tier with a `screens` collection): `tier`, `pack` (null when none is named), `screens` (one entry per screen not retired or removed, with `id`, `state` one of `drawn`, `exempt` or `missing`, and `file` for a drawn one or `reason` for an exempt one) and `counts` per state.
C2: `sio-docs mockups exempt (<ID>… | --missing) --reason <text> --issue <n>` MUST set `mockup: none — <text>` in the front matter of each named screen, or of every screen whose state is `missing`, drafting a released item as `draft` does (or editing its open draft, or a never-released item in place), and MUST record each drafted item with kind `editorial` and summary `mockup exemption: <text> (#<n>)`.
C3: `mockups exempt` MUST check every named item before writing anything, and MUST refuse, writing nothing, a reason that is empty or spans several lines, an ID that is not a screen, a screen that has a mockup, a missing `--issue`, and both IDs and `--missing`.
C4: `sio-docs mockups pack <id>` MUST write `"mockups": {"pack": "<id>"}` into the tier's `.specitout/docs.json` entry, keeping every other key and the file's formatting of two-space indentation.
C5: `mockups pack` MUST refuse, writing nothing, while any screen's state is `missing`, listing those screens and naming `sio-docs mockups exempt --missing --reason "<text>" --issue <n>` as the way to exempt them; it MUST refuse an `<id>` that C1 of R-DOCS-030 rejects.
C6: When the `mockitdown` package can be imported, `mockups pack` MUST refuse a pack it does not have, listing the packs it has; when it cannot, it MUST write the pack and report `"pack_checked": false`.
C7: Neither command MUST release anything; the exemptions are released by the caller's `release --bump patch --tier <tier>`.
<!-- file: TC-1.md -->
---
id: TC-1
title: Listing the screens
verifies: [C1]
---

`SpecItOut/tests/test_design_tier.py`: a tier with a drawn, an exempt, a missing and a retired screen; `mockups` prints `pack` null, three entries with states `drawn` (with `file`), `exempt` (with `reason`) and `missing`, and counts 1, 1, 1.
<!-- file: TC-2.md -->
---
id: TC-2
title: Bulk exemption
verifies: [C2, C3, C7]
---

`SpecItOut/tests/test_design_tier.py`: after a first release of three screens without mockups, `mockups exempt --missing --reason "later" --issue 6` writes `mockup: none — later` in a draft of each and records three `editorial` change records with summary `mockup exemption: later (#6)`; the tier VERSION is unchanged until `release`. Each refusal of C3 leaves every item and draft unchanged.
<!-- file: TC-3.md -->
---
id: TC-3
title: Naming the pack
verifies: [C4, C5, C6]
---

`SpecItOut/tests/test_design_tier.py`: `mockups pack swiftui` with a missing screen refuses, naming it and `mockups exempt --missing`, and leaves `docs.json` byte-for-byte unchanged; after the exemption it writes `"mockups": {"pack": "swiftui"}` and keeps the other keys. With a stub `mockitdown` module offering `swiftui` only, `mockups pack nosuch` refuses listing `swiftui`; with no `mockitdown` importable it writes the pack and reports `pack_checked: false`.
<!-- file: prose.md -->
The migration path for a design tier made before mockups were required (issue #6). HackCAD has 131 screens
and dialogs and no mockup: hand-editing 131 items is not a migration. The developer (or `design-auditor`) runs

    vio-docs mockups exempt --missing --reason "designed before mockups were required; the design audit backfills it" --issue <n>
    vio-docs release --bump patch --tier design --summary "mockup exemptions"
    vio-docs mockups pack swiftui

and the design tier is gated from then on. Each exemption is an honest record that the screen has no picture
yet, and `design-auditor` replaces exemptions with real mockups at each audit (R-VIBE-026). An exemption is
`editorial` and released as a patch: it changes nothing the product must do.

`mockups pack` refuses while screens are missing, because naming the pack turns each of them into a check
error, and `vio commit` refuses a failing check.
