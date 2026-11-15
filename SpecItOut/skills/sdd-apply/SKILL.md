---
name: sdd-apply
description: Use when a definition or specification change issue is approved and must be released: records released, version bumped, site rebuilt and checked, branch merged, issue closed.
---

# sdd-apply

1. `sio-policy need change-control versioning review-policy`.
2. Confirm the issue carries `approved` (or the review preset makes the gate automatic); otherwise stop.
3. `sio change validate` must report `ok`.
4. `sio change apply <issue> --bump <patch|minor> --summary "<what changed, citing the issue>"`
   (major only on the developer's direction).
5. Then run `sdd-handoff`, then `sdd-capture`.
6. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
