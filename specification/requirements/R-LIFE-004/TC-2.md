---
id: TC-2
title: Ranking
verifies: [C4, C5, C6, C7, C8]
---

`SpecItOut/tests/test_templates.py`: `Matching.test_apple`, `test_android`, `test_rust_and_go`, `test_servers` (`go-service` first,
`node-prototype-server` then `generic` last), `test_web` and `test_generic_is_always_last`. `--kind other` returning
only `generic` has no automated test yet.
