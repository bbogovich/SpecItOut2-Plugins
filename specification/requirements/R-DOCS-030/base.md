---
id: R-DOCS-030
title: "Design tier: a mockup or an exemption per screen"
status: active
version: 0.8.0
rev: 0
page: DOCS.1
slot: reqs
order: 30
hash: a00be18613e0
source: [F-DOCS-12]
constrained_by: [A-DOCS-5]
requires: [R-DOCS-024]
---

C1: The page-plan check MUST read the tier's mockup pack from its `.specitout/docs.json` entry as `"mockups": {"pack": "<id>"}`, and MUST report as an error a `mockups` value that is not an object or a `pack` that is not a non-empty string of lower-case letters, digits and hyphens.
C2: A screen (an item of the `screens` collection, `SCR-` or `DLG-`) MUST count as having a mockup exactly when `{{mockup}}` renders one for it (R-DOCS-023.C8): a `mockup.html`, a `.mockitdown` file, or a top-level image; a fenced `mockitdown` block in `prose.md` or any other file MUST NOT count.
C3: A screen MUST count as exempt when its front matter has `mockup: none — <reason>` (an em dash, or ` - `), the reason being non-empty text on that line; a `mockup` key in any other form, or on an item that is not a screen, MUST be reported as an error `<ID>: mockup: must be "none — <reason>"`.
C4: When the tier names a pack, the check MUST report as an error each screen not retired or removed with neither a mockup nor an exemption: `<ID>: no mockup and no exemption — draw it in the <pack> pack (a .mockitdown file in its folder) or write mockup: none — <reason>`.
C5: When the tier names no pack, the check MUST NOT fail on a screen without a mockup; `coverage` MUST instead warn with the message of C4 (naming the pack as `base`) for each such screen, and once per tier `design tier names no mockup pack ("mockups": {"pack": …} in .specitout/docs.json): screens without a mockup are warnings until it does (vio-docs mockups pack <id>)`.
C6: `coverage` MUST warn `<ID>: has a mockup; its exemption is stale` for a screen with both.
C7: For a screen whose mockup is a `.mockitdown` file, `coverage` MUST warn `<ID>: E<n> is not tagged in the mockup (.id("E<n>"))` for each `E` clause the file does not tag.
C8: For a `.mockitdown` mockup that names a pack with `pack: "<id>"` in its `@Screen(…)` attribute other than the tier's pack, `coverage` MUST warn `<ID>: the mockup draws in <id>, the tier's pack is <pack>`.
C9: `coverage` MUST add the line `mockups: <a> drawn, <b> exempt, <c> missing of <n> screens` counting the screens not retired or removed.
<!-- file: TC-1.md -->
---
id: TC-1
title: Missing mockup: error with a pack, warning without
verifies: [C1, C4, C5]
---

`SpecItOut/tests/test_design_tier.py`: a design tier fixture with one screen and no mockup. With `"mockups": {"pack": "swiftui"}` `check` fails with `SCR-…: no mockup and no exemption — draw it in the swiftui pack`; with no `mockups` key `check` passes and `coverage` lists the same message (pack `base`) and the once-per-tier warning; `"mockups": {"pack": "Swift UI"}` and `"mockups": "swiftui"` are check errors.
<!-- file: TC-2.md -->
---
id: TC-2
title: What counts as a mockup, and the exemption
verifies: [C2, C3, C6]
---

`SpecItOut/tests/test_design_tier.py`, pack named: each of `screen.mockitdown`, `mockup.html` and a top-level `mockup.png` makes the screen pass; a `mockitdown` fence in `prose.md` alone does not; `mockup: none — a system dialog` passes, as does `mockup: none - a system dialog`; `mockup: none`, `mockup: todo` and `mockup: none — …` on a use case are check errors; a screen with both a `.mockitdown` file and an exemption passes with the stale-exemption warning in `coverage`.
<!-- file: TC-3.md -->
---
id: TC-3
title: Tags, pack and counts in coverage
verifies: [C7, C8, C9]
---

`SpecItOut/tests/test_design_tier.py`: a `.mockitdown` mockup tagging `E1` of a screen with `E1` and `E2` gives the warning for `E2` only; one with `@Screen(pack: "fluent")` in a tier whose pack is `swiftui` gives the pack warning; a tier with three screens (drawn, exempt, missing) and one retired screen prints `mockups: 1 drawn, 1 exempt, 1 missing of 3 screens`.
<!-- file: prose.md -->
A screen nobody has drawn used to pass every check (issue #6): `check_mockup` in `sio_pages.py` validated a
mockup's tags and callouts when there was one, and said nothing when there was none. The developer decided that
every screen and dialog has a mockup or a one-line exemption, and that a screen with neither is a check error.

What counts as a mockup is what the site shows as one, so the check and `{{mockup}}` can never disagree. A
mockitdown block pasted into the prose is not a mockup: it carries no `.id` tags the check can compare with
the `E` clauses. The exemption follows the form features already use for a design they do not need,
`design: none — <reason>`.

The error applies only once the tier names its pack (R-DOCS-031 names it). Until then the same finding is a
coverage warning, so design tiers made before this change keep building; naming the pack is the migration
step, and `vio-docs mockups pack` refuses it while screens still lack both.
