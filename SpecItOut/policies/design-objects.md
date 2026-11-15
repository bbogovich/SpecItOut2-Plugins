# Design objects

A design object is an item `UX-n` with a `level`: `screen`, `component`, `flow`, `sequence` or
`tokens`. One serving a single feature is scoped in that feature's folder (`design/UX-n/`); one
serving several lives in `definition/design/` and lists them in `serves:`. Library-owned components
live in the library's definition; the library's specification holds the UI requirements.

| Level | Clauses | Tracked files |
|---|---|---|
| screen | `E` elements (`name: kind — what`), `S` states (`state x: condition → shown`), `I` interactions (`event → effect`), `A` accessibility, `T` tokens | `layout.mockitdown` (or `layout.md` with ASCII) |
| component | `E` parts, `S` states, `F` props | `layout.md` |
| flow | numbered steps as clauses | — (diagram generated) |
| sequence | actor-to-system messages only; interactions between components are architecture views (VW) | — |
| tokens | one clause per token | DTCG `tokens.json` export |

The Elements table on the site is generated from `E` clauses. In the mockup, an element carries its
clause's label (`@E3`). Requirements cite elements as `UX-1.E3`. Screenshots are cited assets, never the
authority. A design change to a shared object flags every feature it serves.

**Mockups in mockitdown** (P73). A design object's mockup is a tracked file of the item, `*.mockitdown`
(version line `mockitdown: 1`; the old `mockitout` spelling is accepted with a warning for one release). Levels:
app (structure), flow (a use case as steps), screen, component, library. Label every element a clause
describes `@E<n>`, matching clause `E<n>`; `@ref(F-n.ACk)` ties an element to a criterion; `@go(UX-n)` is
navigation and matches an `I` clause; states are `variant S<n>` blocks. Import components with
`use "<relative url>"` (another project's library by qualified, pinned ID) and images with
`Image(src: "<relative url>")`, both relative to the file. Check with `sio-mockit check` and
`sio-mockit elements`. Detailed editing happens in MockItOut; its edits are drafts like any other.

