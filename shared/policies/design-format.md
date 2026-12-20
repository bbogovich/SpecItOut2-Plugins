# The design tier (P79)

The design says how a person uses the product: the steps through the app, what each screen shows and how
it behaves. The definition says what and for whom, and never names a screen, a control, a UI state or a
navigation path; anything that does belongs here. A product without a UI has no design tier.

**Use cases bridge the two.** Goal-level use cases (`F-AREA-n.UC-k`: actor, goal, outcome) are written in the
definition during clarification, usually by the UX designer with the stakeholders, and the acceptance
criteria are drawn from their outcomes. The design's use cases (`UC-AREA-nn`) `realizes` them with steps,
screens and alternatives. Interaction flows (`FL-`) are design only.

## Items

One folder per item, flat inside its kind's folder (`design/usecases/UC-DEF-05/usecase.md`). The primary
file is closed front matter plus one labelled clause per line; `prose.md` holds explanation, not
obligation. Write items through `sio-docs new`, `draft` and `record` as change-control says.

| Kind | ID | Folder | Clause letters |
|---|---|---|---|
| Use case | `UC-AREA-nn` | usecases/ | G goal · P precondition · T trigger · S step · X alternative · O outcome and record · K gate · W without the app |
| Flow | `FL-AREA-nn` | flows/ | N node |
| Screen, dialog | `SCR-AREA-nn`, `DLG-AREA-nn` | screens/ | E element · S state · I interaction · A accessibility |
| Journey | `JR-PER` | journeys/ | J step · H hand-off · B budget |
| App structure | `APP-n` | structure/ | V view · N navigation rule · W window · R role default |
| Pattern | `PAT-n` | structure/ | R rule · X example |
| State model | `ST-n` | structure/ | S state · T transition · V validation |
| UX requirement | `UXR-AREA-nnn` | requirements/ | C clause (MUST/SHOULD) · V verification |
| Token, component, library | `TOK-n`, `CMP-n`, `LIB-n` | system/ | K value · E element · S state · U usage rule |
| Decision, question | `UXD-n`, `UXQ-n` | decisions/, questions/ | D · Y why · A alternatives; Q · O option · R resolution |

- The area code comes from `design/areas.md`; add a row before using a new one.
- `maturity` is `stub`, `draft`, `review` or `done`. A missing clause group renders as "To write.", so a
  stub is an honest placeholder; never pad one with invented content.
- An alternative cites its step: `X2: S5 — sio fails → the sheet stays open with Retry`.
- Steps are numbered by their clause labels. Insert with a new label (`S3a`), never by renumbering.

## Relations (front matter)

| Key | On | Points to |
|---|---|---|
| `serves` | any item | the features or change requests it exists for (`F-SYNC-12`, `F-SYNC-12.CR-2`); scoped to its own clauses when several share it (`F-SYNC-13 (E5 I3)`) |
| `satisfies` | use cases, screens, UX requirements | acceptance criteria made observably true (`F-SYNC-12.AC3`) |
| `realizes` | use case; flow | a goal-level use case (`F-SYNC-12.UC-1`); the flow's use case |
| `persona`, `actors` | use cases, journeys | `PER-n` (or `all`); agents and other roles |
| `screens`, `flow` | use cases | the screens and dialogs it passes through; its flow |
| `uses`, `over` | screens | components and patterns it is built from; the screen it opens over |
| `applies_to` | UX requirements, state models | what it constrains |
| `affects`, `supersedes` | decisions | its reach; the decision it replaces |
| `used_by` | screens | free text for a scope no use case list carries ("every gate") |

- An item serving several features scopes each to the parts it bears on: `serves: [F-SYNC-12, F-SYNC-13 (E5 I3 S4)]`
  — F-13 drives only E5, I3 and S4; an unscoped feature drives the rest. A change to F-13 then names those
  clauses as the ones to revisit.
- A design shared by several products (one design repository, several definitions) cites features
  qualified by product: `serves: [Calendar:F-3, Shots:F-1 (E2)]`.
- An item no feature drives (usability feedback, a design-system rule) comes from a `design-request` issue
  and cites it in `source`, or is a UX requirement (`UXR-`).
- References point upstream only: the design cites the definition (`F-`, `PER-`, `SRC-`), never the
  specification. The specification cites the design (`design: [UXR-GEN-003, DLG-DEF-02.E3]`).
- Cite a clause when only that clause matters (`DLG-DEF-02.E3`), so other changes raise no suspect.
- Reverse relations are generated (a screen's use cases are the use cases that list it); never write both
  directions.

## Mockups and diagrams

- **Every screen and dialog has a mockup or an exemption.** A mockup is a `*.mockitdown` file in the item
  folder (mockitdown, the standard: SwiftUI-style views rendered in a design pack; the site's Markdown
  extension renders the fence), drawn in the pack the design tier names in its `.specitout/docs.json`
  entry, `"mockups": {"pack": "<id>"}` (new design tiers get `base` at init, or `--mockup-pack <id>`; the
  manifest `sdd.json` never names it; `sio-docs mockups` prints it). An image (`mockup.png`) is for what
  mockitdown cannot show yet: a screenshot captured from the running build, or an imported design.
  `mockup.html` is kept only for older items. When no picture can help (a system dialog the app does not
  draw), the front matter says why in one line: `mockup: none — <reason>`. A screenshot illustrates; the
  clauses are the authority.
- **What happens without either.** Once the tier names its pack, a screen with neither fails
  `sio-docs check`, and `sio issues` refuses `ready` and the work queue (`enqueue --action implement`) for
  an issue citing it, directly or through a requirement's `design` front matter, with details
  `mockups_missing` (when the documents cannot be read the result says `design_gate: unavailable: <reason>`
  and refuses nothing). Until the pack is named the same finding is only a coverage warning.
- **Migrating an existing tier** is never done by editing each item by hand. `sio-docs mockups` lists
  every screen as `drawn`, `exempt` or `missing`; `sio-docs mockups exempt --missing --reason "<text>"
  --issue <n>` (or the IDs instead of `--missing`) drafts and records one `mockup: none — <text>` change
  for many screens at once, which the caller releases with `release --bump patch --tier <tier>`; then
  `sio-docs mockups pack <id>` names the pack, refusing while any screen is still `missing`. Draw the
  screens that deserve a picture afterwards; the exemption of a screen that gains a mockup is then stale.
- Tag every element a clause describes `.id("E<n>")`, matching clause `E<n>`, and tie it to what it
  satisfies with `.ref("F-SYNC-12.AC3")` (the Elements table lists both). Mark a numbered part with
  `.callout("<text>")`. Navigation targets are written in the `I` clauses, not in the mockup. Check with
  `sio-docs check` (every `.id` is an E clause; every `.ref` resolves upstream).
- `callouts.md` numbers the marked parts: `N[ @ x,y][ → E3, S2]: text`. Every marker has a callout and
  every callout a marker; each cites the clauses it explains. An image takes its marker positions from
  `@ x,y`.
- A flow's chart is generated from its N clauses: `N1: start "label" [SCR-…] → N2`, kinds start, action,
  decision, gate, agent, end; a decision lists its branches `→ N3 "yes" | N4 "no"`. A hand-drawn
  `chart.mmd` overrides it and must show the same nodes and edges. `sequence.mmd` is optional.
- Proposing a mockup change on an issue: a comment with the before and after as fenced `mockitdown`
  blocks and the clause changes; forges do not render the fence, the app and the browser extension do.

## Pins and suspects

Each item records `pins` (derived, written by `record` and a first `release`): the version of every
upstream tier when it last changed. `sio-docs suspects` lists citations whose upstream item changed after
that pin; a clause citation (`F-SYNC-12.AC3`) only when that clause changed; a scoped one names its parts. A
suspect is resolved by a change record, or, when nothing needs to change, by `sio-docs repin <ID>` with
the reason on the issue. Upstream tiers in another repository are named in `docs.json`
(`{"tier": "definition", "repository": "../X-Definition"}`) and read there.

## Older projects

A project without a design tier keeps its design objects as `UX-n` items in `definition/design/` (or
scoped in a feature), with the screen clauses above. Moving them follows P79 §4: each becomes a design item
with a new ID and `alias: UX-n`, recorded as one change set in each tier. New design work goes in the
design tier.

## Pages

- `design/outline.md` is the site's navigation and reading order; every page plan in `narrative/` is in it.
- A page plan places items with directives: `<!-- each: screens area=DEF -->` (in full),
  `<!-- list: usecases area=DEF template=usecase.row -->` (a table), `<!-- include: ID -->`,
  `<!-- diagram: FL-… -->`. Each item is rendered in full on exactly one page.
- Render templates come from the plugin; a file in `design/templates/` overrides one for this project.
- `docs/` and the nav are generated: run `sio-docs build`, never edit them.

## Checks

`sio-docs check` fails on an unresolved or downstream reference, a clause letter the kind does not allow,
an alternative citing a missing step, a marker without a callout or the reverse, a callout or flow node
citing a missing clause, an item rendered twice or never, an outline out of step with the plans, a
`mockup:` that is not `none — <reason>`, and, once the pack is named, a screen with no mockup and no
exemption (`SCR-…: no mockup and no exemption`).
`sio-docs coverage --tier design` warns, without failing, about features no design item serves (a feature
with no UI says `design: none — <reason>`), screens no use case reaches, use cases without a persona, flow
or screen, and maturity counts; and about a screen with neither mockup nor exemption while no pack is named
(and that the tier names none), a stale exemption (the screen has a mockup), an `E` clause not tagged
`.id("E<n>")` in its `.mockitdown`, and a mockup drawn in another pack than the tier's. It ends with the
mockup counts, `mockups: <n> drawn, <n> exempt, <n> missing of <n> screens`.
