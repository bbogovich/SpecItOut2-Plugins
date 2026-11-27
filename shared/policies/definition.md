# The definition

The definition says what the product is for, who it serves and what it does — never how.

**Features** are items `definition/features/F-AREA-n/` (`F-SYNC-3`), the area code from `definition/areas.md`
(add a row before using a new one), numbered within the area and never reused. A feature keeps its ID when its
area changes. A definition with bare `F-n` IDs gains codes with `sio-docs rename F-n F-AREA-n`: an editorial
record that keeps `F-n` as an alias (other tiers' citations still resolve, no suspect is raised) and rewrites
the tier's front-matter citations; review the text mentions it lists. A feature's
clauses: `G` the problem or goal, `C` capabilities, `AC` acceptance criteria (observable, numbered
across the feature, never reused), `A` what it affects, `N` notes. Its readers' text is `prose.md`.

**Use cases** arrive with the feature (P63): files `usecases/UC-n.md` in its folder, with actor, goal,
precondition and outcome. They are written during clarification, usually by the UX designer with the
stakeholders, and the acceptance criteria are drawn from their outcomes (an `AC` names the use case it
comes from: `AC3: … (UC-1)`). Steps through screens, and interaction flows, are the design tier's, which
realizes each goal-level use case. A feature none of whose use cases can be written is under-defined:
raise it, do not invent one.

**Change requests**: the PO's request is an issue; on approval its outcome is the feature's change
record `F-n.CR-m` (kind additive, revision, correction, clarification, editorial or retire). The
effective acceptance criteria are simply the current `AC` clauses.

**Personas** (`personas/PER-n/`) cite evidence and carry no fictional biography; unvalidated ones are
marked `assumed`. **Decisions** (`decisions/DEC-n/`) record a product choice and what it constrains.
**Sources** (`sources/SRC-n.md`) quote the request or document verbatim; cite them as `SRC-n#anchor`.

**Ingest** (skill `sdd-ingest`). Documents arrive as one batch `ING-n` (`sio source ingest --file …`):
one source per document. Text is extracted from Markdown, HTML, DOCX, PPTX (with notes), XLSX (tables)
and SVG; images embedded in Office files are copied out; PDFs, screenshots and other images are kept as
assets the agent reads (cited `SRC-n#p4`, `SRC-n#slide-7`, `SRC-n#<what a region shows>`); an Apple
Pages, Keynote or Numbers file keeps its preview (`--convert` exports a PDF through the app). A design
repository ingests into its own sources (`--tier design`). `ingest-analyst` proposes candidates on the
batch's issue — definition candidates (feature, change to `F-n`, use case, persona, domain note) and
design candidates (new design items, changes to existing ones located with `sio-docs locate`) — each
citing its anchor; it never creates items. The PO decides the definition candidates and the designer the
design ones; a change to an existing design item becomes a design issue the designer approves. A revised
document is a new source; features citing changed passages are suspect.

**Overview pages** (OV.1–OV.7, GLOSS, PROC.n) are narrative with page IDs, edited in place with a
revision row. A rule found in overview prose becomes a feature or reaches the specification as
intake; it is never left as an unnumbered requirement. The glossary's source is `primer/glossary.md`.

A stable definition (1.0.0) has complete overview pages, features in every family, every feature
approved with its use cases and acceptance criteria, and no open clarification.
