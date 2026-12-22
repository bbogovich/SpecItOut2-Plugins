---
id: TC-5
title: Policy text on weak matches and capture checks
verifies: [C13, C14]
---

C13: `runtime/tests/test_vault_weak_match.py` `PolicyLevelTests.test_policies_state_no_level_and_name_vectors_status`:
the shipped `vault-retrieval` and `vault-capture` policies state no figure on a line about weak matches and
name `sio-vault vectors status`. C14 is to be written by #39: the capture policy's check command includes
`--hybrid`.
