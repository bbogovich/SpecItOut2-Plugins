---
id: R-ISSUE-028
title: Migration onto a forge and repository creation
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 2b76f7222599
source: [F-ISSUE-7]
requires: [R-ISSUE-027, R-ISSUE-024]
constrained_by: [A-ISSUE-10]
decisions: [ADR-ISSUE-4]
order: 28
reverse_engineered: true
---

C1: `sio issues migrate [--to github|gitea] [--owner O --repo R] [--api-base URL]` MUST be a dry run reporting `issues`, `open`, `already_created`, `to_create` and the `labels` to provision, unless `--apply` is given.
C2: The target forge MUST default to the one the origin remote is on, with owner and repository from the remote; Gitea MUST have an API base from `--api-base`, sdd.json or `forges.gitea`.
C3: Migration MUST be refused on a project that already uses a forge, and when the local ids are not exactly 1 to n.
C4: Migration MUST be refused unless the numbers the forge has used, issues and pull requests together, are 1 to k created by this migration with the local titles in order; it then resumes after k.
C5: With `--apply`, migration MUST provision labels, then create each remaining issue in id order with its title, body, labels and hidden block, pausing 1 second between creations on GitHub, and stop when the forge assigns a different number.
C6: Migration MUST record on each issue file the forge, its number and a baseline of what the forge holds, commit them, and only then write the forge to sdd.json.
C7: After writing sdd.json, migration MUST run a sync and report a `next` step that names any writes still pending.
C8: `sio issues forge --create github|gitea [--owner O] [--name N] [--public] [--host H] [--description D]` MUST be refused when the project already has a forge or an origin remote, or when no signed-in CLI account matches.
C9: It MUST create the repository with `gh repo create` or `gt repo create` (private unless `--public`; owner the signed-in account; name the folder name), make it the origin remote, push when HEAD exists, and then migrate.
C10: When the migration after `--create` fails, the repository MUST be kept and the result's `next` MUST say what remains to do.
