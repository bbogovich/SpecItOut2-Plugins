# The definition

The definition says what the product is for, who it serves and what it does — never how.

**Features** are items `definition/features/F-n/`, grouped by `family` in front matter. A feature's
clauses: `G` the problem or goal, `C` capabilities, `AC` acceptance criteria (observable, numbered
across the feature, never reused), `A` what it affects, `N` notes. Its readers' text is `prose.md`.

**Use cases** arrive with the feature (P63): files `usecases/UC-n.md` in its folder, with actor,
precondition, steps and outcome. Design refines them through the feature's change records. A
feature none of whose use cases can be written is under-defined: raise it, do not invent one.

**Change requests**: the PO's request is an issue; on approval its outcome is the feature's change
record `F-n.CR-m` (kind additive, revision, correction, clarification, editorial or retire). The
effective acceptance criteria are simply the current `AC` clauses.

**Personas** (`personas/PER-n/`) cite evidence and carry no fictional biography; unvalidated ones are
marked `assumed`. **Decisions** (`decisions/DEC-n/`) record a product choice and what it constrains.
**Sources** (`sources/SRC-n.md`) quote the request or document verbatim; cite them as `SRC-n#anchor`.

**Ingest.** Documents arrive as one batch `ING-n` (`sio source ingest --file …`): one source per
document, text extracted from Markdown, DOCX and PPTX, anything else kept as an asset the agent reads
(cited by page or slide, `SRC-n#p4`). `ingest-analyst` proposes candidates on the batch's issue (new
feature, change to `F-n`, design note, domain note, question), each citing its anchor; it never creates
items. The owner accepts or rejects each in one sitting, and accepted ones go through `sdd-define`. A
revised document is a new source; features citing changed passages are suspect.

**Overview pages** (OV.1–OV.7, GLOSS, PROC.n) are narrative with page IDs, edited in place with a
revision row. A rule found in overview prose becomes a feature or reaches the specification as
intake; it is never left as an unnumbered requirement. The glossary's source is `primer/glossary.md`.

A stable definition (1.0.0) has complete overview pages, features in every family, every feature
approved with its use cases and acceptance criteria, and no open clarification.
