---
id: TC-1
title: Init plan
verifies: [C1, C2, C3, C4]
---

`SpecItOut/tests/test_templates.py`: `InitPlan.test_profiles_are_derived` (rust/axum service, android mobile app, react, go CLI, macroquad)
and `InitPlan.test_plan_files_and_manifest_base`. The unknown-template refusal has no automated test yet: `sio init
… --impl-kind cli --template nope` exits non-zero with `no template 'nope'`.
