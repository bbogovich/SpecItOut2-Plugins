---
id: TC-1
title: vault-policy topics
verifies: [C1]
---

`SIO-Vault/bin/vault-policy` prints the retrieval policy then the capture policy; `vault-policy vault-capture`
prints only the capture policy; `vault-policy nosuch` exits 2 and its stderr names `vault-retrieval,
vault-capture`. The launcher test `SpecItOut/tests/test_launchers.py` (section 1) runs it through a symbolic
link. No automated test yet. for the topic handling.
