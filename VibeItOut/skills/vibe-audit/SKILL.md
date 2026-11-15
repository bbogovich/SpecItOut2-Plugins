---
name: vibe-audit
description: Use when a VibeItOut prototype's audit is due, its health is amber or red, before graduation, or on request: runs the four auditors and queues refactors.
---

# vibe-audit

1. `sio-policy need vibe-audit delegation`. `sio-cost mark <task> --issue <n>` first; `sio-cost record --issue <n>` last (policy `delegation`).
2. `sio health`; keep its JSON for the auditors.
3. Delegate in parallel, each with the health JSON: `definition-auditor`, `specification-auditor`,
   `code-auditor`, `site-auditor`. Each commits its own fixes with `sio commit` and files issues.
4. `sio health --mark-audit`.
5. Report per auditor: fixed, queued (refactor and spec-sync issues), questions for the developer.

Agents: start `definition-auditor`, `specification-auditor`, `code-auditor`, `site-auditor` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
