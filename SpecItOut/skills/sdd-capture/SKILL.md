---
name: sdd-capture
description: Use right after an issue reaches verified, at the end of a batch or a release, or when asked to wrap up: vault capture, daily log, deferred follow-ups.
---

# sdd-capture

1. `sio-policy need issues-client` (the vault policies are in context from VaultItOut).
2. Capture what the work taught and log the outcomes, abandoned approaches included (`vault-capture`).
3. File deferred follow-ups as issues.
4. Leave the issue open — closing is the developer's sign-off (`issues-client`).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
