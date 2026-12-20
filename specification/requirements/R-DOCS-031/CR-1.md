---
id: R-DOCS-031.CR-1
target: R-DOCS-031
kind: correction
version: 0.9.2
date: 2026-12-20
issue: 27
summary: "as built (#27): exempt refuses retired screens, existing exemptions, invalid mockup values and open drafts that already have a mockup, and --missing with nothing to exempt changes nothing; an open draft is recorded, a never-released screen edited in place"
from: c54d9cca12b9
to: e2549e4e6984
---

## Clauses

@ C2 edit
~ `sio-docs mockups exempt (<ID>… | --missing) --reason <text> --issue <n>` MUST set `mockup: none — <text>` in the front matter of each named screen, or of every screen whose state is `missing`, drafting a released item as `draft` does (or editing {+and recording +}its open draft, or a never-released item in [-place),-]{+place, which is not recorded),+} and MUST record each [-drafted-]{+item+} [-item-]{+it drafts or whose draft it takes+} with kind `editorial` and summary `mockup exemption: <text> (#<n>)`.
@ C3 edit
~ `mockups exempt` MUST check every {+item it would change (the +}named [-item-]{+ones, or every missing screen)+} before writing anything, and MUST refuse, writing nothing, a reason that is empty or spans several lines, an ID that is not a screen, a screen that {+is retired or removed, a screen that +}has a mockup, a {+screen that already has an exemption or an invalid `mockup:` value (it never overwrites either), a screen whose open draft already has a mockup or a `mockup:` key, a +}missing {+or non-numeric +}`--issue`,[- and-] both IDs and [-`--missing`.-]{+`--missing`, and neither.+}

## Files

(none)
