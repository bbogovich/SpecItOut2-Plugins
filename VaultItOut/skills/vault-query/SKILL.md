---
name: vault-query
description: Query the vault knowledge graph BEFORE deriving a fact, debugging, researching, choosing an approach, reading source to infer intent, or searching the web; also on an error or in an unfamiliar area.
---

# vault-query

1. `vault-policy vault-retrieval` (already in context from session start — run it only if it is not).
2. Start with `sio-vault context "<2–4 distinctive terms>" --keyword <scope>`; read, expand and report
   feedback exactly as the policy says.
3. If the vault lacks it and you work it out, use the `vault-capture` skill.

Tools: `sio-vault` (alias `vg`) and `vault-policy` are the VaultItOut plugin's `bin/` commands (on the PATH while it is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
