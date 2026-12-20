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
