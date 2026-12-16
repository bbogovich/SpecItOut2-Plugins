---
id: R-PLUG-001
title: Build sequence and failure handling
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 1
source: [F-PLUG-1]
constrained_by: [A-PLUG-1]
reverse_engineered: true
hash: f6e2331b85f9
pins: [specification@0.7.1]
---

C1: The release builder MUST first run every `tests/test_*.py` of the repository, and MUST exit 1 before staging anything when one of them fails.
C2: The release builder MUST stage each plugin afresh in `release/.staging/<plugin>/`, removing an earlier staging folder first, for `sio-vault` (folder `SIO-Vault`), `specitout` (`SpecItOut`) and `vibeitout` (`VibeItOut`).
C3: The release builder MUST take each plugin's version from `version` in its `.claude-plugin/plugin.json`.
C4: The release builder MUST run each staged plugin's build step (`scripts/build_sio_vault.py`, `scripts/build_plugin.py`, `scripts/build_vibeitout.py`) inside the stage with `--runtime <repository>/runtime`, then each staged `tests/test_*.py` with the stage as working directory.
C5: The release builder MUST set `SPECITOUT_EXAMPLES` for those runs to `Proposals/NewFormats` beside the repository, unless the environment already sets it.
C6: A failing build step MUST skip that plugin's tests and be reported as `<plugin>: scripts/<script> failed`; a failing test as `<plugin>: tests/<name>`.
C7: When staging, a build step or a test failed, the release builder MUST exit 1, release nothing, and leave the staged plugins in `release/.staging` for inspection.
C8: On success the release builder MUST print `build: OK — <plugin> <version>, … in release/` and exit 0.
