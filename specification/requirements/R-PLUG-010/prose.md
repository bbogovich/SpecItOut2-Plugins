SIO-Vault is standalone (it takes nothing from shared/) and is the only plugin that owns the vault. Its smoke
tests run the real vault client, so they need a reachable vault configured in `~/.claude/specitout.json`.
