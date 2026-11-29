The CLI hosts the API and the app connects, the opposite direction from telemetry. It is loopback only: the
vault holds private material and there is no remote surface to protect with authentication. The standard
library has no file-event API, so the watcher polls.

Migrated from R-VAULT-033 of the earlier specification (SRC-17), with the earlier A-VAULT-1's `vg serve`.
