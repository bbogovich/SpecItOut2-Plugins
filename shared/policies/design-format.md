# The design tier (P79)

The design says how a person uses the product: the steps through the app, what each screen shows and how
it behaves. The definition says what and for whom, and never names a screen, a control, a UI state or a
navigation path; anything that does belongs here. A product without a UI has no design tier.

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
| `serves` | any item | the features or change requests it exists for (`F-12`, `F-12.CR-2`) |
| `satisfies` | use cases, screens, UX requirements | acceptance criteria made observably true (`F-12.AC3`) |
| `realizes` | use case; flow | a goal-level use case (`F-12.UC-1`); the flow's use case |
| `persona`, `actors` | use cases, journeys | `PER-n` (or `all`); agents and other roles |
| `screens`, `flow` | use cases | the screens and dialogs it passes through; its flow |
| `uses`, `over` | screens | components and patterns it is built from; the screen it opens over |
| `applies_to` | UX requirements, state models | what it constrains |
| `affects`, `supersedes` | decisions | its reach; the decision it replaces |
| `used_by` | screens | free text for a scope no use case list carries ("every gate") |

- References point upstream only: the design cites the definition (`F-`, `PER-`, `SRC-`), never the
  specification. The specification cites the design (`design: [UXR-GEN-003, DLG-DEF-02.E3]`).
- Cite a clause when only that clause matters (`DLG-DEF-02.E3`), so other changes raise no suspect.
- Reverse relations are generated (a screen's use cases are the use cases that list it); never write both
  directions.

## Mockups and diagrams

- A screen's mockup is one of `mockup.html`, a `*.mockitdown` file (when the site's MkDocs config loads the
  mockitdown extension), or an image exported from a design app or captured from the running build
  (`mockup.png`), in the item folder. A screenshot illustrates; the clauses are the authority.
- In mockitdown (version line `mockitdown: 1`), label every element a clause describes `@E<n>`, matching
  clause `E<n>`; `@ref(F-n.ACk)` ties an element to a criterion; `@go(SCR-…)` is navigation and matches an
  `I` clause; states are `variant S<n>` blocks. Import components with `use "<relative url>"` (another
  project's library by qualified, pinned ID) and images with `Image(src: "<relative url>")`. Check with
  `sio-mockit check` and `sio-mockit elements`. Detailed editing happens in MockItOut; its edits are drafts.
- `callouts.md` numbers the marked parts: `N[ @ x,y][ → E3, S2]: text`. Every marker has a callout and
  every callout a marker; each cites the clauses it explains. An image takes its marker positions from
  `@ x,y`.
- A flow's chart is generated from its N clauses: `N1: start "label" [SCR-…] → N2`, kinds start, action,
  decision, gate, agent, end; a decision lists its branches `→ N3 "yes" | N4 "no"`. A hand-drawn
  `chart.mmd` overrides it and must show the same nodes and edges. `sequence.mmd` is optional.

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
citing a missing clause, an item rendered twice or never, and an outline out of step with the plans.
`sio-docs coverage --tier design` warns, without failing, about features no design item serves (a feature
with no UI says `design: none — <reason>`), screens no use case reaches, use cases without a persona, flow
or screen, and maturity counts.
