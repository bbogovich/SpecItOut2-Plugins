---
id: R-DOCS-006
title: Change record format
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 6
hash: 51fb55ec09a0
source: [F-DOCS-2]
constrained_by: [A-DOCS-2]
requires: [R-DOCS-003]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: A change record MUST start with front matter holding `id: <ID>.CR-<n>`, `target: <ID>`, the record's head keys (R-DOCS-005.C6), `from: <hash before>` and `to: <hash after>`.
C2: Its `## Clauses` section MUST list operations keyed by clause label, never by line number, or `(none)`: `@ meta.<key>` with a `-` old and a `+` new value, `@ <label> insert after <label or ^>` with `+` lines, `@ <label> edit` with `~` lines, `@ <label> replace` with `-` and `+` lines, `@ <label> delete` with `-` lines, and `@ order` with `= <labels>` when the clause order differs from what the other operations give.
C3: A changed clause MUST be written as `edit`, a word diff marking `[-removed-]` and `{+added+}` text, when the two texts contain none of those markers and their word similarity ratio is at least 0.5, and as `replace` otherwise.
C4: Its `## Files` section MUST hold one fenced `diff` block with a unified diff, one line of context, of each tracked file that changed (`/dev/null` for an added or removed file), or `(none)`.
C5: Front-matter operations MUST cover only normative keys, never tool or placement keys (R-DOCS-001.C6).
