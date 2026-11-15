# Changelog

## 0.2.0 — 2026-11-15
- Sole owner of the vault skills, agents, policies, hooks and commands; only the vault client package is copied, from `../runtime`.

## 0.1.1 — 2026-11-15
- Moved into SpecItOut-Plugins; `build_vaultitout.py` copies from `../SpecItOut` by default; marketplace `specitout-plugins`.

## 0.1.0 — 2026-11-15
- First build: the vault split out of SpecItOut so it can be enabled globally while SpecItOut and VibeItOut
  are enabled per project (audit D55).
- Copied from SpecItOut-Plugin 2.0.0-proposal.13 (`shared.json`): `sio-vault`, the vault runtime, the
  `vault-retrieval` and `vault-capture` policies, skills `vault-query`, `vault-capture`, `vault-maintain`,
  agents `vault-librarian`, `vault-scribe`, `vault-curator` (`sio-policy` references adapted to `vault-policy`).
- Own: `bin/vg` (alias), `bin/vault-policy`, `scripts/vault_hook.py` (SessionStart, Stop),
  `scripts/build_vaultitout.py`.
