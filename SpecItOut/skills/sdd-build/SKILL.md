---
name: sdd-build
description: Use after any change to a definition or specification tree, before committing, or when asked to build, preview or check the site. Compiles Tier A into the MkDocs tree and verifies it.
---

# sdd-build

1. `sio-docs build` — regenerates `docs/`, `mkdocs.yml` and `primer/map.md`.
2. `sio-docs check` — replay, hashes, slots, references, navigation, freshness. A failure is real: never edit
   `CR-*.md`, `base.md` or `docs/` to make it pass.
3. Optional: `mkdocs build --strict`. A past version: `sio-docs build --at <v> --out <dir>`.

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
