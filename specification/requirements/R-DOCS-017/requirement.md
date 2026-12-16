---
id: R-DOCS-017
title: Locating and ordering items
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 17
hash: 052d72edb128
source: [F-DOCS-6]
constrained_by: [A-DOCS-1, A-DOCS-4]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `locate TEXT` MUST take the lower-case words of TEXT (runs of letters and digits) of two or more characters, without stop words, and stop with `locate needs a few words` when none remain.
C2: `locate` MUST score each item not retired or removed, in the tier named by `--tier` or in every tier, by the sum of ln(1 + N/df) over the words it shares with TEXT in its title, clauses and `.mockitdown`, `.md` and `.html` tracked files (N items searched, df items containing the word), times 1.5 when a shared word is in its title.
C3: `locate` MUST print a JSON list of at most `--limit` (default 8) matches, best first, each with `score` (two decimals), `tier`, `id`, `title`, `words` and up to six matching `clauses`.
C4: `order [ID…] [--tier T]` MUST print the items of each tier (or, with IDs, their prerequisite closure in that tier), each after its prerequisites and ties by ID, as `<ID> · <status> · <title>` with ` · requires <IDs>` when it has prerequisites; the items of a cycle MUST follow in ID order.
C5: `order` and the cycle check MUST count only prerequisites that are items of the same tier; a qualified `<Name>:<ID>` prerequisite is another project's.
