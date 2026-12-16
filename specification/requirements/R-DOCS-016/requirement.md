---
id: R-DOCS-016
title: "Reading items: show, lens, changes, map"
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 16
hash: 117fd0667f05
source: [F-DOCS-6]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `show ID` MUST print `<ID> · <status> · <version> r<rev> · <title>`, followed by ` · <key>: <values>` for each of `scope`, `source`, `requires`, `uses`, `realizes`, `serves` and `constrained_by` the item has, then its clauses, then `# required by: <IDs>` when items of its tier require it.
C2: `show --raw` MUST print the primary file instead; `--prose` MUST add `# prose.md` and the prose, `--tests` each `TC-<n>.md` or `TC-M<n>.md` under `# <file>`, and `--history` one line `CR-<n> <version> <date> <kind> <issue> — <summary>` per record.
C3: `lens ID` MUST print the item's `show` view, then `# stands on:` with the view of each item of its tier cited in `requires`, `constrained_by`, `uses` or `source`, `# realized by: <ID> · <title>` for each item whose `realizes` names it, `# owns (scoped):` with the view of each item scoped to it, and `# required by: <IDs>`.
C4: `changes FROM TO` MUST print, for each item of the tier whose state at TO differs from its state at FROM, `## <ID> · <CR-k@version …>` and the clause operations between the two states, or `## <ID> · new · <title>` and its clauses for an item that did not exist at FROM, and end with `# <n> item(s) changed in (FROM, TO]`.
C5: `changes --each` MUST instead print each record whose version is in (FROM, TO] as `## <ID>.CR-<k> · <version> · <kind> · <summary>` with its operations (and its file diffs with `--files`); `--why` MUST add a line `> CR-<k> <kind>: <summary>` per record in range.
C6: `map`, and every `build`, MUST write `<source>/primer/map.md`: a heading `# <tier title> — item map (generated)` and one row `id | kind | status | version r# | page | title` per item, sorted by ID.
