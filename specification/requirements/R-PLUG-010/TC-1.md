---
id: TC-1
title: SIO-Vault build step in a full build
verifies: [C1, C2, C3, C4, C5, C6]
---

Run by `build.py` on every build; its summary line is printed. Check: `release/sio-vault/current/lib/specitout/`
holds only `__init__.py`, `config.py`, `vault/`, `hosts/` and `ref/`; adding `sio-policy` to a SIO-Vault
policy text fails the step. No automated test of the step itself yet.
