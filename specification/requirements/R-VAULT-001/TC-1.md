---
id: TC-1
title: Session-start output
verifies: [C1, C2, C4, C9]
---

Run `printf '{}' | python3 SIO-Vault/scripts/vault_hook.py session-start` with the plugin's `bin/` launchers
working: stdout parses as one JSON object; `hookSpecificOutput.additionalContext` starts with
`Vault `, contains `notes,`, `links (`, `typed), indexed`, then `Vector retrieval:`, then the use rule, then the
first line of each policy file in the order retrieval, capture. `vault_hook.py context` prints the same state
text and rule and neither policy's heading. No automated test yet.
