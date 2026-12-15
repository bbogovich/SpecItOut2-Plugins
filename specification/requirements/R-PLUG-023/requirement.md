---
id: R-PLUG-023
title: OpenCode installer
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 23
source: [F-PLUG-7]
constrained_by: [A-PLUG-7]
requires: [R-PLUG-011]
reverse_engineered: true
hash: b48628883e00
pins: [specification@0.5.1]
---

C1: The OpenCode installer (`python -m specitout.hosts.opencode --plugin ROOT [--project DIR] [--config-dir D] [--check | --uninstall]`) MUST install `sio-vault` into the configuration folder (`--config-dir`, default `$OPENCODE_CONFIG_DIR` or `~/.config/opencode`) and its `opencode.json`, and any other plugin into `<DIR>/.opencode` and `<DIR>/opencode.json`.
C2: For a plugin other than `sio-vault`, a call without `--project` MUST exit with `<name> is enabled per project: pass --project <dir>`.
C3: When the plugin has `hosts/opencode/<name>/server.ts`, the OpenCode installer MUST link `plugins/<name>` to that folder, replacing an older link, and MUST stop with `<link> exists and is not a link: move it away first` when something else is there.
C4: The OpenCode installer MUST write each `agents/*.md` of the plugin as an OpenCode agent with the same body, front matter `description`, `mode: subagent`, a `permissions` deny for `edit` when its tools have none of `Edit`, `Write` and `MultiEdit` and for `shell` when they lack `Bash`, and a generated marker; other keys such as `model` are dropped.
C5: The OpenCode installer MUST leave an agent file it did not generate unchanged and report it as a problem, and MUST remove generated agents the plugin no longer has.
C6: The OpenCode installer MUST add the plugin's `skills` folder to `skills` and, for `sio-vault`, `policies/vault-retrieval.md` and `policies/vault-capture.md` to `instructions`, replacing entries for another copy of the same plugin or file and keeping every other key and entry.
C7: An `opencode.jsonc` without `opencode.json`, or an `opencode.json` that is not valid JSON, MUST be reported as a problem and left unchanged.
C8: `--check` MUST write nothing and report each missing or stale part; `--uninstall` MUST remove the link, the generated agents and the entries it added.
C9: The OpenCode installer MUST print each change, each problem as `PROBLEM <problem>`, and a final line `<name> for OpenCode (<global or project dir>): installed|checked|removed`, with `, <n> problem(s)` and exit 1 when there are problems.
