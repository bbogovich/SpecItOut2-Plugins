The event log is what `sio-vault curation` and the app's monitoring read: for every expanded note it records
the link that brought it in. It is written whether or not the app runs, and it can never affect a command.

Migrated from R-VAULT-021 of the earlier specification (SRC-17) and the earlier A-VAULT-3 (telemetry writer).
As built, `read` and `node` write no `note_read` event.
