---
name: sdd-research
description: Use for a research spike in a definition or domain project: one question, answered by a context page with sources and open questions.
---

# sdd-research

1. `sio-policy need agent-contract issues-client`.
2. Delegate `researcher` with the spike issue: vault and specification first, then the web.
3. The result is an uncommitted context page; the developer's save is the decision. Comment the citation on
   each originating issue.

Agents: start `researcher` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
