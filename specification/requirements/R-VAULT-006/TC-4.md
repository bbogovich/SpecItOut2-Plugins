---
id: TC-4
title: A keyword that is a project id
verifies: [C10]
---

`runtime/tests/test_vault_project_scope.py` `KeywordProjectWarningTests.test_a_carried_keyword_that_is_a_project_id_warns`
(with `hackcad` both a carried keyword and an inventory id, `search` and `context` with `--keyword hackcad` return their
results and a `warning` naming `--project hackcad`) and `test_an_ordinary_keyword_does_not_warn`.
