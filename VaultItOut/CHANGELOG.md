# Changelog

## 0.3.0 — 2026-11-15
- **Vector retrieval** (R-VAULT-043 – 047): `vg index` splits notes into heading chunks (title and keywords
  prefixed), stores one bge-small-en-v1.5 vector per chunk in the index database, and re-embeds only changed
  chunks; `vg context` seeds from reciprocal rank fusion of full-text and vector rankings and names each match's
  best section; capture, memory, trouble and edit refuse a near-copy (cosine ≥ 0.95, `--allow-similar`) and return
  close notes as link candidates; `vg curation` lists similar unlinked pairs (0.90–0.95).
- **Full-text ranking by query coverage** (R-VAULT-007, -008): one any-term pass, window ≥ 200, coverage score,
  bm25 (weights for every column) as the tie-break.
- `sio-vault vectors status|build|sync`: initial load and catch-up for notes changed outside the client; the
  session-start hook runs `vectors sync` in the background (at most every 10 minutes) and reports coverage.
- Embedders, called as a process (R-VAULT-027): `native/vg-embed` (Swift + Accelerate, macOS) and
  `native/vg-embed-py` (onnxruntime + numpy in their own venv, Linux); both match the reference model
  (cosine ≥ 0.9999999, identical tokens). `scripts/setup_embedder.sh` builds/installs one and fetches the pinned
  model with SHA-256 checks. Without an embedder everything works full-text only and says so.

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
