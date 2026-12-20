---
id: R-VAULT-006
title: Keyword and project scopes narrow; they never boost
status: active
version: 0.10.0
rev: 1
page: VAULT.1
slot: reqs
order: 6
source: [F-VAULT-3, F-VAULT-7]
constrained_by: [A-VAULT-3]
reverse_engineered: true
hash: fd658eb33571
pins: [specification@0.7.1]
---

C1: `--keyword K[,K]` (repeatable; all ANDed) MUST restrict the results of `search`, `context`, `neighborhood` and `route` to notes carrying every given keyword, applied inside the full-text query and to the vector list before fusion.
C2: The keyword restriction MUST also apply to graph expansion, unless `--keyword-expand off` limits it to the matches.
C3: A keyword MUST NOT change a note's score.
C4: A `--keyword`, `--from-keyword`, `--to-keyword` or `--via-keyword` value that no indexed note carries MUST be the error `{"error": "unknown keyword '<k>'", "nearest": […]}` with exit 2, `nearest` holding up to five carried keywords (containing or contained in it first, then by string similarity, then by note count); "carried" is decided against the index, not against `KEYWORDS.md`.
C5: When the unknown keyword is a project id, the error MUST add the hint `'<k>' is a project id: scope with --project <k> instead of --keyword.`
C6: A carried keyword whose scope matches nothing MUST return an empty result whose hint names `vg keywords`.
C7: `--project a,b` MUST keep the seeds (search matches and the vector list) to notes in any of the named projects, resolving an inventory alias or name to its id, and MUST NOT restrict graph expansion.
C8: A project id that no note carries and the inventory does not define MUST be the error `unknown project '<id>'` with `nearest` ids and exit 2; an inventory project that no note carries MUST return an empty result with a hint saying it has no notes yet.
C9: A query refused for an unknown keyword or project MUST still be logged, with zero results, in the query log and the event log.
C10: A `--keyword` that notes carry and that is also a project id MUST run as given, and the answer MUST carry a `warning` naming `--project <k>`.
