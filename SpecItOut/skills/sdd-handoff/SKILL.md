---
name: sdd-handoff
description: Use after a definition or specification release, to push the changed items to the downstream project as stamped intake issues.
---

# sdd-handoff

1. `sio-policy need versioning issues-client`.
2. `sio handoff --to <downstream> --from <last handed-off version>` — review the dry run.
3. `--file` to create the issues. Report the issue numbers.

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
