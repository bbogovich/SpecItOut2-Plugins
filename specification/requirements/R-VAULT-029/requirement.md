---
id: R-VAULT-029
title: Configuration resolution
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 29
source: [F-VAULT-9, F-VAULT-10]
constrained_by: [A-VAULT-1]
reverse_engineered: true
hash: 0390ba922a41
---

C1: The configuration MUST be resolved with this precedence: the command-line overrides `--vault`, `--db`, `--config` and `--port`; then `VG_VAULT`, `VG_DB`, `VG_CONFIG` and `VG_PORT`; then the configuration file; then the built-in defaults.
C2: The configuration file MUST be `~/.claude/specitout.json`, or the legacy `~/.specitout/config.json` when only that exists; a file that is not valid JSON MUST be the error `Config file <path> is not valid JSON: …`.
C3: The defaults MUST be `vault` `~/Documents/DevNotes`, `db` `~/.specitout/vault-graph.sqlite`, `port` 4720, `monitor` enabled on port 4721, `logs` enabled in `~/.claude/specitout/logs` with 7 days' retention, `memoryDir` `Memory`, `dailyDir` `DailyNotes`, `inboxDir` `0-Inbox`, `projectsDir` `Projects`, `maxFtsBytes` 524288 and empty exclusions, with every default path under the home folder.
C4: The lists `readOnlyPrefixes` and `ignoreDirs` MUST replace their defaults when the file sets them, and the objects `monitor`, `logs`, `statistics`, `issues` and `tokens` MUST merge key by key with theirs.
C5: `exclude.folders` MUST be normalised to vault-relative prefixes ending in `/`, and `exclude.tags` to lower case without `#`.
C6: `VG_LOG_DIR`, `VG_LOG_ENABLED`, `VG_MONITOR_PORT` and `VG_MONITOR_ENABLED` MUST override the log and monitor settings, the values `0`, `false`, `no` and `off` reading as false.
C7: `sio-vault config --init [--force]` MUST write the canonical file from the effective configuration (vault, db, port, monitor, issues, logs, the folders, the read-only prefixes and the exclusions), carrying a legacy file's values forward, and MUST leave an existing file unchanged unless `--force` is given.
