---
name: sdd-prototype
description: Use in a prototype project (review preset prototype) for every request: records the request, updates features and requirements, releases, and queues the work, in one pass before any code.
---

# sdd-prototype

1. `sio-policy need prototype change-control versioning issues-client`. New prototypes use the
   VibeItOut plugin; this skill serves prototype projects already under SpecItOut.
2. `sio source add --title … --text "<the developer's words>"`.
3. Features and requirements: `sio-docs new` for new items, `sio-docs draft` + `sio-docs record` for changes; test cases with them.
4. `sio-docs release --bump <patch|minor> --summary …` (no approval in this preset), then `sio-docs build`.
5. File the issues (`sio issues create --spec-ref …`), then build from the queue (`sdd-implement`).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
