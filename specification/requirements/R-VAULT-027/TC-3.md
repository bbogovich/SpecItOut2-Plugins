---
id: TC-3
title: Store unavailable and the template
verifies: [C5, C7]
---

With `store.kind` `postgres` and nothing listening on the port, `sio-vault stats` exits 2 with an error starting
`Vault store unavailable`; in a copy of the template, `setup.sh` leaves `secrets/postgres_password` with mode
600 and prints a block containing `"kind": "postgres"`. No automated test yet.
