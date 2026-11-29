---
id: TC-3
title: The embedder process and its absence
verifies: [C5, C6, C7]
---

`runtime/tests/test_vectors.py` `TestWithoutEmbedder.test_r_vault_027_everything_works_and_says_full_text` and the
`TestWithEmbedder` cases, which talk to the installed embedder over the JSON-lines protocol (skipped when none is installed);
`runtime/tests/test_vault_enrich.py` `TestModelProfiles.test_default_model_falls_back_to_the_installed_one`.
