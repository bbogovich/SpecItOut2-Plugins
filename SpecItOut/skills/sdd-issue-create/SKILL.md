---
name: sdd-issue-create
description: Use when the developer wants to file an issue in a SpecItOut project of any kind. Asks for the type first, then title, description and what that type must cite; files it as the developer.
---

# sdd-issue-create

1. `sio-policy need issues-client lifecycle`.
2. `sio env` for the project's kinds; offer only the issue types valid there (lifecycle policy).
3. Ask for type, title, description, and its citations (`--spec-ref` in the citation grammar).
4. `sio issues create --project <p> --actor human:<alias> --type … --title … --body … [--spec-ref …]`.
5. Report the new issue's number and label. Filing only: never draft wording.

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
