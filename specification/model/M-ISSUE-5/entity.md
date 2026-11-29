---
id: M-ISSUE-5
title: Project issue settings
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: entities
hash: 876c09944a12
order: 5
reverse_engineered: true
---

F1: kind: string or list · `definition`, `design`, `specification`, `implementation` (`spec` read as `specification`); `prototype` for VibeItOut
F2: project: string · the project's name (default: the folder name)
F3: forge: enum · `none`, `github`, `gitea` (`gitlab` reported unsupported)
F4: owner, repo: string · the forge repository
F5: forgeChoice: enum · `declined`
F6: labels: list · `{name, description}`, a local project's topical labels
F7: github, gitea: map · `apiBase`, `tokenEnv`, `agentAccounts`
I1: A token MUST never be stored in sdd.json.
