---
id: R-DOCS-015
title: "Check: placement, citations, prerequisites and the site"
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 15
hash: a7efcda3c86b
source: [F-DOCS-5]
constrained_by: [A-DOCS-3]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `check` MUST report `<ID>: page <page> has no narrative page` and `<ID>: slot <slot> not found on <page>` for an item placed on a missing page or slot.
C2: In a slot tier, `check` MUST report `<ID>: <key> cites <ref>, which does not resolve` for a citation in `source`, `uses`, `realizes`, `requires`, `serves`, `constrains`, `constrained_by` or `scope` that is neither an item of the tier nor an upstream item, unless it is qualified `<Name>:`, is not shaped like an ID (`ref_pattern`), or starts with one of the tier's `external_prefixes`.
C3: `check` MUST report a citation of an item's former ID within its own tier as `cites <old>, renamed <new> (sio-docs rename rewrites it)`, a citation qualified by an upstream tier's name but absent there as `which is not in <name>'s <tiers>`, and a citation shaped like an upstream tier's IDs but absent there as `which is not in the upstream <tiers>`.
C4: `check` MUST report an item that requires itself, requires a clause (`a prerequisite is a whole item, not a clause`), or, while active, requires a retired or removed item, and each cycle of prerequisites as `requires cycle: <A> → <B> → <A>`, starting from its smallest ID.
C5: `check` MUST rebuild the tier into `.tt-check/` under the project root and report each generated page that is missing (`docs/<prefix><page>: missing — run sio-docs build`) or different (`… differs from the source — hand-edited, or run sio-docs build`).
C6: In a slot tier, `check` MUST report `nav: <path> is not a generated page` for a site-file target under the tier's prefix that is not generated, and `nav: <path> is generated but not in the navigation` for a generated page missing from the site file.
C7: `check` MUST print `  FAIL [<tier>] <problem>` per problem and `<tier>: OK` or `<tier>: <n> problem(s)` per tier, and exit 1 when any tier has a problem, 0 otherwise.
