---
id: TC-5
title: Policy text on weak matches and capture checks
verifies: [C13, C14]
---

C13: `runtime/tests/test_vault_weak_match.py` `PolicyLevelTests.test_policies_state_no_level_and_name_vectors_status`:
the shipped `vault-retrieval` and `vault-capture` policies state no figure on a line about weak matches and
name `sio-vault vectors status`. C14: `runtime/tests/test_vault_capture_checks.py`
`CapturePolicyTests.test_c14_the_check_step_is_a_hybrid_search`: the shipped `vault-capture` policy's check step is
`sio-vault search "<key phrase>" --hybrid --keyword <scope> --limit 5`.
