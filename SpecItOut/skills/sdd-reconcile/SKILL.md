---
name: sdd-reconcile
description: Use in an implementation or specification project when its upstream has moved: an issue at spec-drift, a spec-sync, a pin to advance, a bug waiting on an upstream correction, or suspected divergence.
---

# sdd-reconcile

1. `sio-policy need versioning issues-client conventions lifecycle`.
2. `sio reconcile` — what moved upstream since the pin, as clause operations per item (dry run).
3. For each item: already satisfied (comment the evidence; set `in-review` for the developer's
   sign-off), needs work (`--file` creates spec-sync issues), or the upstream is wrong (file a
   correction upstream). Labels and comments only.
4. `sio correct status --release`: bugs at `spec-gap` whose correction is approved return to `diagnosed`.
5. Move the pin only when every item is accounted for: edit `specVersion`/`upstream.<name>.pin` in one
   commit (`conventions`).
6. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
