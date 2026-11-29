The command-line client that agents, hooks, skills and the developer call. Every command is one short-lived
process that loads the configuration (`runtime/specitout/config.py`), selects the index store, runs one
operation and prints one JSON object.

Migrated from A-VAULT-1 of the earlier specification (SRC-17); the command is now `sio-vault`, with `vg` kept
as an alias.
