---
name: vibe-graduate
description: Use when the developer decides a VibeItOut prototype is ready to become a product: checks readiness, freezes it and initializes the SpecItOut repositories for the rebuild.
---

# vibe-graduate

1. `sio-policy need graduation delegation`. `sio-cost mark <task> --issue <n>` first; `sio-cost record --issue <n>` last (policy `delegation`).
2. The decision is the developer's: confirm it, then record it as the graduation policy says.
3. `sio graduate --check`; show the failing points. For each, the developer fixes it (`vibe-change`,
   `vibe-audit`) or accepts it as a known gap.
4. `sio run stop`; `sio graduate --freeze`, then `--apply`.
5. Ask for the directory, product name and layout; `sio graduate --to D --name N --layout
   federated|consolidated`; on confirmation, `--apply`.
6. Report the repositories and the next step in the new SpecItOut project.

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
