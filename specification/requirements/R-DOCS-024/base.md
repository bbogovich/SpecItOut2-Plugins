---
id: R-DOCS-024
title: "Design tier: checks and coverage"
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 24
hash: 0478462f61f2
source: [F-DOCS-9]
constrained_by: [A-DOCS-5]
requires: [R-DOCS-023]
reverse_engineered: true
---

C1: The page-plan check MUST report `outline.md is missing`, `outline: <page> has no page plan` and `page plan <page> is not in the outline`.
C2: The page-plan check MUST report an item not retired or removed that is `rendered in full on no page` or `rendered in full on <n> pages`.
C3: The page-plan check MUST report a clause whose letter is not in its collection's `letters`.
C4: The page-plan check MUST report a citation in `persona`, `screens`, `flow`, `uxr`, `realizes`, `serves`, `satisfies`, `uses`, `over`, `applies_to`, `affects`, `supersedes`, `requires` or `design` of a downstream item (`R-`, `A-`, `M-`, `ADR-`, `TC-`, `IT-`), and one that does not resolve unless it is a configured label, starts with an `external_prefixes` entry, or is qualified by a name that is not an upstream alias.
C5: The page-plan check MUST report an `X` clause citing a missing step, a mockup tag `.id("E<n>")` with no `E<n>` clause, a mockup `.ref(...)` that is downstream or does not resolve, an image callout without a position, a marker without a callout or the reverse, and a callout citing a missing clause.
C6: The page-plan check MUST report an `N` clause that is not a node, a node naming a screen that does not resolve, an edge to a missing node or citing a missing clause, a `chart.mmd` whose nodes or edges differ from the `N` clauses, and a design ID that does not resolve in another `.mmd` file.
C7: `coverage` MUST warn, without failing, about a screen no use case lists in `screens`, a use case without a persona, flow or screen, an upstream feature with a bare `F-<n>` ID that no design item serves unless it is retired or says `design: none`, and the counts of each `maturity`.
C8: `coverage` MUST print `  warn [<tier>] <warning>` per warning and `<tier>: <n> coverage warning(s), <m> error(s) (sio-docs check)`.
<!-- file: TC-1.md -->
---
id: TC-1
title: Errors
verifies: [C1, C2, C3, C4, C5, C6]
---

`SpecItOut/tests/test_design_tier.py`: "unresolved reference", "downstream reference", "clause letter not allowed", "alternative cites a missing step", "marker without callout", "callout cites a missing clause", "flow node leads nowhere", "item rendered twice", "item rendered nowhere", "page plan missing from the outline", "chart.mmd disagrees with the N clauses", "check passes on the tier".
<!-- file: TC-2.md -->
---
id: TC-2
title: Coverage
verifies: [C7, C8]
---

`SpecItOut/tests/test_design_tier.py`: "coverage warns about an unreached screen"; `VibeItOut/tests/test_vibe.py` `DesignTier.test_04_commit_readiness_and_coverage` (`F-2: no design item serves this feature`) and `DesignTier.test_02_design_items_link_to_the_definition` (no warning for a served `F-1`).
<!-- file: prose.md -->
Coverage warnings are information; they never fail a build or a check.
