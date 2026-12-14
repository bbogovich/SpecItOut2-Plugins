---
id: TC-3
title: Capture policy, skills and agents
verifies: [C6, C7, C8, C9, C10, C11]
---

`SIO-Vault/policies/vault-capture.md` names `trouble`, `memory`, `capture`, `log`, `--confidence`,
`--keywords`, `--project`, `--link`, "Researched information needs citations", `--supersedes` and
"Daily log", and "write only through `sio-vault`". Each `SIO-Vault/skills/*/SKILL.md` names `vault-policy`;
each `SIO-Vault/agents/*.md` front matter has `tools: Bash, Read, Glob, Grep`; `vault-curator.md` contains
"at most 20 notes curated per pass", "Never delete a note", "Never change a note's body", "Never write to a
read-only area" and "Needs developer decision". Their front matter `effort` is `medium`, `low` and `low` (`tests/test_build.py`). The rest is checked by reading the files; no other automated test yet.
