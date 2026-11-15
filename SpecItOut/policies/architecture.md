# Architecture and the data model (the Architect stage)

**Items** in the specification: elements `A-AREA-n` (`level` system · container · component;
clauses `P` provides, `U uses A-…`, `K` constraint, `D data: M-…` owned), entities `M-AREA-n`
(`level` entity · value · enum · event · message · file; `F name: type [· key|unique|optional|
default=v] — note`, `R name: → M-… (0..1|1|0..*|1..*)`, `I` invariant, `E` enum value), decisions
`ADR-n` (MADR: `D`, `O` rejected, `C` consequence; `status`, `constrains`), views `VW-n`.

**Who cites whom.** A requirement names what it depends on in `constrained_by`; an element or entity
names the requirements it implements in `realizes`; a decision names what it governs in `constrains`.
Each relation is written once, on its own side.

**Scope rules**
- SC1 A folder's location is its scope; `scope:` matches it (checked).
- SC2 A scoped item may reference global items and items scoped to the same requirement.
- SC3 A global item never references a scoped one.
- SC4 Another requirement must not cite a scoped item — promote it instead.
- SC5 `sio-docs promote ID --summary …` moves the folder and records one `@ meta.scope`; the ID stays.
- SC6 A global item cited by one requirement only may be moved into it (offered, never automatic).
- SC7 Retiring a requirement retires its scoped items in the same change set.
- SC8 A scoped item renders on its requirement's page; global items on architecture and model pages.

**Impact and suspects.** Before recording, run `sio-docs lens <ID>` for the requirement and `sio-docs suspects`
after release: every item citing a changed element or entity is suspect until reviewed.

**Narrative** for architecture follows arc42's order (context, strategy, building blocks, runtime,
deployment, crosscutting concepts, decisions, risks). As-built architecture is the implementation
site's job; it cites these items and says how the code realizes them.
