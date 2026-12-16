---
id: R-PLUG-005
title: Stripping and validating the staged plugins
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 5
source: [F-PLUG-1]
constrained_by: [A-PLUG-1]
requires: [R-PLUG-001]
reverse_engineered: true
hash: ab4717ab16ae
pins: [specification@0.7.1]
---

C1: Once every plugin has built and passed its tests, the release builder MUST remove from each stage the `tests/` folder, every `scripts/build_*.py`, every `__pycache__` folder and every `.DS_Store` and `*.pyc` file.
C2: The release builder MUST keep every other file under `scripts/`.
C3: When `claude` is on the PATH, the release builder MUST run `claude plugin validate . --strict` in each stage and fail the build for each plugin that does not validate, reported as `<plugin>: claude plugin validate --strict`.
C4: When `claude` is not on the PATH, the release builder MUST skip validation and print `note: claude not on PATH — plugins not validated`.
