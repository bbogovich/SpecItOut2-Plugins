---
id: TC-1
title: Policies say it
verifies: [C1, C2, C3]
---

`SpecItOut/tests/test_policy_guard.py` (or a new policy test): the built `design-format` policy names `mockup: none —`, `mockups.pack`, `mockups exempt --missing` and the refusal at `ready`, lists the missing mockup under its checks, and does not contain `pip install mockitdown`; the built `docs-sites` policy names `MOCKITDOWN_SOURCE` and `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`; the policy audit of `./build.sh` passes.
