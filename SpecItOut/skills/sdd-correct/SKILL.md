---
name: sdd-correct
description: Use when a bug is reported or a verification or acceptance item fails: diagnosis, routing to the layer at fault, the upstream correction, and the fix with its regression item.
---

# sdd-correct

1. `sio-policy need lifecycle issues-client test-first`.
2. Delegate `issue-reviewer` with the bug: it reproduces it, names the layer at fault and records spec
   references. Code → `diagnosed`. Above the code it runs `sio correct file <bug> --layer <layer>`,
   which files the correction upstream and holds the bug at `spec-gap`.
3. Upstream, in that project: `sdd-revise` (specification), `sdd-architect` (architecture),
   `sdd-design` or `sdd-define` (design, definition); then `sdd-apply` and `sdd-handoff`.
4. Here: `sio correct status --release`; a bug back at `diagnosed` goes to `sdd-implement` (failing
   test first). It is verified only after its correction is applied.
5. A failed item gets its regression item: `sio items add … --replaces <V-n.k>`; QA decides it.
6. `sdd-capture` (a trouble note for every diagnosed bug). Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `issue-reviewer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
