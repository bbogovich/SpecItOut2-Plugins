---
id: R-VAULT-004
title: Note format and the closed relation vocabulary
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 4
source: [F-VAULT-2]
constrained_by: [A-VAULT-2]
reverse_engineered: true
hash: ea403d32444c
---

C1: The indexer MUST read a note's front matter from a leading `---` block as a subset of YAML: `key: value` scalars, inline lists `[a, b]`, block lists, and a `links:` block of items with `target`, `rel` (one relation or a list of them), `weight`, `priority` and `note`.
C2: A note's title MUST be its `title`, else its file name without `.md`; its type MUST be one of `concept`, `decision`, `troubleshooting`, `toolchain`, `derived`, `memory`, `reference`, `spec`, `project`, `daily`, `index`, else empty; its status MUST be one of `active`, `draft`, `superseded`, `wrong`, else `active`; its confidence MUST default to `derived`.
C3: A note's tags MUST be its front-matter `tags` (lower-cased, without `#`) and the inline `#tags` of its body outside code and headings; its keywords MUST be its front-matter `keywords`, lower-cased and de-duplicated in written order, plus every tag that the first column of `KEYWORDS.md` in the vault root declares.
C4: Every edge MUST carry one relation from the closed vocabulary that `sio-vault vocab` prints; a relation of an earlier vocabulary (for example `prereq`, `see-also`, `parent`) MUST be mapped forward and recorded as a `legacy-rel` issue, and any other relation MUST become `relates-to` and be recorded as an `invalid-rel` issue.
C5: An edge's weight MUST be, in order of precedence: the link's `weight` clamped to [0, 1] (a value that is not a finite number becomes 0.3); else its `priority`, mapped 1→1.00, 2→0.85, 3→0.60, 4→0.40, 5→0.20; else the relation's default weight.
C6: A body wikilink `[[target]]` outside code, to a target no front-matter link names, MUST become an untyped `relates-to` edge of weight 0.25, and an embed `![[target]]` one of weight 0.9.
C7: A link target MUST resolve, in order: a relative path against the linking note's folder; a path, exactly or as a path suffix; a file name, preferring among several notes the one sharing the longest folder prefix with the linking note (recorded as an `ambiguous-link` issue); a target that resolves to no note MUST be kept as a dangling edge and recorded as a `dangling-link` issue.
C8: Every relation of the vocabulary MUST have a default weight, an inverse and a group, the groups being structural, causal, dependency, implementation, evidential, temporal, comparative and navigational.
