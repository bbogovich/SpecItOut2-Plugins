---
name: vibe-init
description: Use to start a new prototype with VibeItOut: one repository with code on main, the definition, specification and implementation site on a docs worktree, and an issues branch.
---

# vibe-init

1. `sio-policy need impl-common dependencies`.
2. Ask only for what is missing: name, parent directory, kind (app, library, cli, service, other),
   language and platform, and a paragraph describing the product. Say that the paragraph is stored
   verbatim in the repository (SRC-1).
3. With a kind: `sio templates match --kind K [--platform P] [--language L]`.
4. Dry run: `sio init --name N --layout prototype --dir D [--impl-kind K --lang L --platform P
   --template ID] --description "<paragraph>"`. Show the plan; on confirmation, rerun with `--apply`.
5. Report the repository, the docs worktree and the template, then pass the paragraph to `vibe-change`
   as the first prompt, from inside the new repository.

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
