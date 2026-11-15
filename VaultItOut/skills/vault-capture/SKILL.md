---
name: vault-capture
description: Write a finding to the vault, autonomously and mid-task, the moment one exists: a root-caused failure, surprising tool behaviour, workaround, new toolchain, recurring problem, unrecorded decision, or work-log entry. No request needed.
---

# vault-capture

1. `vault-policy vault-capture` (already in context from session start — run it only if it is not).
2. Check for an existing note, then write with the command the policy names for the finding.
   If `sio-delegate which vault-capture` names a delegate, it drafts the note; you check and write it.
3. Report one line: `[vault] captured: <path>`.

Tools: `sio-vault` (alias `vg`) and `vault-policy` are the VaultItOut plugin's `bin/` commands (on the PATH while it is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
