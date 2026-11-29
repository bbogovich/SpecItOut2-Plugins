---
id: R-ISSUE-001
title: Project resolution and kind
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: d9b51c26ad63
source: [F-ISSUE-2, F-ISSUE-3]
constrained_by: [A-ISSUE-6, A-ISSUE-13]
order: 1
reverse_engineered: true
---

C1: The project resolver MUST resolve a project from `--project` (a path, or the name of a project already in the index) or else the current directory, to the top level of its git repository.
C2: The project resolver MUST refuse a repository without `.specitout/sdd.json` as not configured for SpecItOut, and MUST NOT treat it as a project without a forge.
C3: The project resolver MUST take the project's tiers from `kind` in sdd.json: one of `definition`, `design`, `specification`, `implementation`, or a list of them, reading `spec` as `specification`.
C4: The project resolver MUST refuse a write to a project whose sdd.json has no `kind`, or an unknown one, as misconfigured.
C5: The project resolver MUST refuse a `kind: prototype` project with a message naming VibeItOut's `vio`.
C6: The project resolver MUST take the backend from `forge` (`none`, `github` or `gitea`; absent means `none`) and refuse any other value as an unknown forge.
C7: The project resolver MUST report a project declaring `forge: gitlab` as an unsupported backend, with `backend`, `backend_status: unsupported` and `project_root` in the error document, and MUST NOT treat it as forge-less.
C8: When `forge` names a forge without `owner` and `repo`, the project resolver MUST take them (and a Gitea `apiBase`) from the origin remote if it points at that forge, and refuse otherwise.
C9: The project resolver MUST identify a project by its repository path with symlinks resolved, and name it by sdd.json `project`, else the folder name.
C10: The prototype shim MUST present a `kind: prototype` project to the client as `kind: implementation` with `prototype: true`, in memory only.
C11: A workspace listing (`--workspace`) MUST list its other members and report an unsupported member under `unsupported` instead of failing.
C12: Reads (`list`, `show`) of indexed issues MUST NOT depend on the project's kind.
