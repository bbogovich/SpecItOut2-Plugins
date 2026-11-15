---
name: sdd-init
description: Use when starting a new product or bringing a repository under SpecItOut: places the definition, specification and implementation (federated, consolidated, standalone or prototype), interviews for the implementation, and creates them.
---

# sdd-init

1. `sio-policy need lifecycle docs-sites impl-common dependencies`. New prototypes use the VibeItOut
   plugin; the `standalone`/`prototype` layouts here serve existing prototype projects (add `prototype`).
2. Interview for what is missing (or delegate to `project-initializer`): name, parent directory,
   layout, existing repositories, then the implementation questions `impl-common` lists.
3. `sio templates match --kind K --platform P [--framework F] [--language L]`; `sio templates show <id>`.
4. Dry run `sio init --name N --layout L --dir D --impl-kind K --lang L --platform P[,P] [--framework F]
   --targets T[,T] [--deps a,b] [--template ID]`; show the plan; on confirmation, `--apply`.
5. `sio-docs check` in each repository; standalone or prototype: merge `.specitout/nav-snippet.yml`
   into `mkdocs.yml`. File the first issues (`sdd-issue-create`); capture the layout (`vault-capture`).

Agents: start `project-initializer` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
