# Conventions: identifiers and citations

**Items** are folders named by a global ID. **Files inside an item** have local IDs and are always
cited through the item.

| Prefix | What | Tier, location |
|---|---|---|
| `F-AREA-n` | Feature (area from `definition/areas.md`; older `F-n` stay as aliases) | definition `features/` |
| `PER-n` · `DEC-n` | Persona · definition decision | definition `personas/` · `decisions/` |
| `UC-AREA-nn` · `FL-` · `SCR-` · `DLG-` · `UXR-` · `JR-PER` · `APP-n` … `UXQ-n` | Design items (policy design-format) | design `design/` |
| `UX-n` | Older design object, in projects without a design tier | definition `design/`, or scoped in a feature |
| `SRC-n` · `ING-n` | Source document · ingest batch (single files) | definition `sources/` |
| `R-AREA-nnn` | Requirement (three-digit number) | specification `requirements/` |
| `A-AREA-n` · `M-AREA-n` · `ADR-n` · `VW-n` | Element · entity · decision · view | specification, or scoped in a requirement |
| `UC-n` · `TC-n` · `TC-Mn` · `IF-n` · `CR-n` | Use case · test · manual test · interface · change record | local files inside an item |
| `IT-n` | Implementation test catalogue entry | implementation site |
| `V-n.n` | Verification item (Test stage) | implementation issues |

**Clause labels** are per collection and permanent: requirement `C` normative, `V` verification;
feature `G` goal, `C` capability, `AC` acceptance criterion, `A` affects, `N` note; element `P`
provides, `U` uses, `K` constraint, `D` data owned; entity `F` field, `R` relation, `I` invariant,
`E` enum value; decision `D` decision, `O` option rejected, `C` consequence; design `E` element,
`S` state, `I` interaction, `A` accessibility, `T` token. A label is **never cited alone**.

**Citation grammar**, everywhere — spec-refs, `Spec-Ref:` trailers, `source:`, `trace:`, vault refs:

    [Name:]ID[.label][@version]      F-12.AC4   R-WS-001.C3@1.40.0   CallSheet:M-CS-3   R-WS-002.TC-1

A clause label has no hyphen (`AC4`, `C3`); a local file keeps its own (`TC-1`, `UC-2`). `Name:` is a
reference project alias from the manifest. A citation is never a path: a folder can move, an ID cannot.

**Commits** cite what they change: the subject cites the issue (`#n`), with the trailers
`Spec-Ref: <citations>` and `Issue: #n`. Code cites the clause it implements in a `trace: <citation>`
comment (e.g. `trace: R-WS-002.C3`).

<!-- only: specitout -->
**Branches** in an implementation repository: `work/<item>`, one per decomposed work item (created by
`sdd-decompose`); `issue/<n>`, one per implementation issue (created by `sdd-implement`), merged into
`work/<item>` by `sdd-verify` after `approved`; `work/<item>` merges into `main` after the batch review
(`sdd-review`). Definition and specification changes use `change/<issue>` (change control).
<!-- /only -->
<!-- only: vibeitout -->
**Branches** of a prototype: `main` (code), `docs` (documents) and the `issues` branch; nothing is branched per item or issue.
<!-- /only -->
