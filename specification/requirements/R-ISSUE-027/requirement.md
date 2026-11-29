---
id: R-ISSUE-027
title: Forge choice
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 5b411c8dbb06
source: [F-ISSUE-7]
constrained_by: [A-ISSUE-10, A-ISSUE-6]
order: 27
reverse_engineered: true
---

C1: The issue client MUST report as undecided a project with `forge: none` (or none set), no `forgeChoice: declined`, and a `remote.origin.url` on github.com or on a host listed in `forges.gitea` of the global configuration.
C2: In an undecided project, `issues create` MUST be refused with `forge_undecided: true`, the detected forge and both ways forward (`sio issues migrate --to <forge> --apply`, `sio issues forge --decline`).
C3: `sio issues forge` MUST report `forge`, `chosen`, `choice`, `detected` and `undecided`, with a `next` step when undecided.
C4: `sio issues forge --decline` MUST write `"forge": "none"` and `"forgeChoice": "declined"` to sdd.json, and MUST be refused on a project that already uses a forge.
C5: With no origin remote and no choice, `sio issues forge` MUST list under `can_create` the accounts `gh auth status` and `gt auth status` report signed in.
C6: The issue client MUST recognise remote URLs in https, ssh and scp forms, with or without `.git`; a Gitea host's API base MUST be its configured `apiBase`, else `<scheme>://<host>/api/v1` (https for ssh remotes).
C7: Writing sdd.json MUST change only `forge`, `owner`, `repo`, `forgeChoice`, `github` and `gitea`, applied to the file as it is on disk.
