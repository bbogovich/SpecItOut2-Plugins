---
id: R-DOCS-030
title: "Design tier: a mockup or an exemption per screen"
status: active
version: 0.9.1
rev: 1
page: DOCS.1
slot: reqs
order: 30
hash: 6819df1df538
source: [F-DOCS-12]
constrained_by: [A-DOCS-5]
requires: [R-DOCS-024]
refs: [R-DOCS-023]
---

C1: The page-plan check MUST read the tier's mockup pack from its `.specitout/docs.json` entry as `"mockups": {"pack": "<id>"}`, and MUST report as an error a `mockups` value that is not an object or a `pack` that is not a non-empty string of lower-case letters, digits and hyphens; a `mockups` object with no `pack` names none.
C2: A screen (an item of the `screens` collection, `SCR-` or `DLG-`) MUST count as having a mockup exactly when `{{mockup}}` renders one for it (R-DOCS-023.C8): a `mockup.html`, a `.mockitdown` file, or a top-level image; a fenced `mockitdown` block in `prose.md` or any other file MUST NOT count.
C3: A screen MUST count as exempt when its front matter has `mockup: none — <reason>` (an em dash, or ` - `), the reason being non-empty text on that line; a `mockup` key in any other form, or on an item that is not a screen, MUST be reported as an error `<ID>: mockup: must be "none — <reason>"`.
C4: When the tier names a pack, the check MUST report as an error each screen not retired or removed with neither a mockup nor an exemption: `<ID>: no mockup and no exemption — draw it in the <pack> pack (a .mockitdown file in its folder) or write mockup: none — <reason>`.
C5: When the tier names no pack, the check MUST NOT fail on a screen without a mockup; `coverage` MUST instead warn with the message of C4 (naming the pack as `base`) for each such screen, and once per tier `design tier names no mockup pack ("mockups": {"pack": …} in .specitout/docs.json): screens without a mockup are warnings until it does (vio-docs mockups pack <id>)`.
C6: `coverage` MUST warn `<ID>: has a mockup; its exemption is stale` for a screen with both.
C7: For a screen whose mockup is a `.mockitdown` file, `coverage` MUST warn `<ID>: E<n> is not tagged in the mockup (.id("E<n>"))` for each `E` clause the file does not tag.
C8: For a `.mockitdown` mockup that names a pack with `pack: "<id>"` in its `@Screen(…)` attribute other than the tier's pack, `coverage` MUST warn `<ID>: the mockup draws in <id>, the tier's pack is <pack>`.
C9: `coverage` MUST add the line `mockups: <a> drawn, <b> exempt, <c> missing of <n> screens` counting the screens not retired or removed.
