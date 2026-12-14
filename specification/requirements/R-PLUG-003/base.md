---
id: R-PLUG-003
title: VibeItOut command renaming
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 3
source: [F-PLUG-2]
constrained_by: [A-PLUG-1]
decisions: [ADR-PLUG-4]
requires: [R-PLUG-002]
reverse_engineered: true
hash: 14fd5a205afe
---

C1: In VibeItOut's stage, the release builder MUST ship a shared `bin/sio`, `bin/sio-docs`, `bin/sio-policy`, `bin/sio-cost` or `bin/sio-delegate` as `bin/vio`, `bin/vio-docs`, `bin/vio-policy`, `bin/vio-cost` or `bin/vio-delegate`.
C2: In every other shared file that decodes as UTF-8 and is not under `templates/`, the release builder MUST replace each command name `sio`, `sio-docs`, `sio-policy`, `sio-cost` and `sio-delegate` with its `vio` form, including where the name follows a regular-expression `\b`.
C3: The renaming MUST NOT change `sio-vault`, a name followed by a word character, a hyphen or a dot and a word character (such as `sio_docs` or `sio.py`), a name preceded by a word character, a dot or a hyphen, or `import sio`.
C4: Shared files under `templates/` and files that are not UTF-8 MUST be shipped unchanged.
C5: The merged `policies/registry.json` of VibeItOut MUST be renamed the same way.
C6: SpecItOut's stage MUST receive the shared files unchanged.
<!-- file: TC-1.md -->
---
id: TC-1
title: VibeItOut's renamed launchers run
verifies: [C1, C2]
---

VibeItOut's build step smoke-tests `bin/vio-docs --help`, `bin/vio-policy list`, `bin/vio-cost --help` and
`bin/vio-delegate --help` (`VibeItOut/scripts/build_vibeitout.py`, `smoke`); `VibeItOut/tests/test_vibe.py`
runs the staged `bin/vio-docs`. These pass only when the renamed launchers exist and call renamed commands.
<!-- file: TC-2.md -->
---
id: TC-2
title: Renaming boundaries
verifies: [C3, C4, C5, C6]
---

Check: `build.rename_commands("policies/x.md", b"sio-policy need; sio-vault; sio_docs; sio.py; import sio; \\bsio\\s", "vio")`
returns `vio-policy need; sio-vault; sio_docs; sio.py; import sio; \bvio\s`; with a path under `templates/`
the bytes are unchanged; with prefix `sio` nothing changes. In a release, `release/vibeitout/current/policies/registry.json`
contains `\\bvio-docs` and no `\\bsio-docs`. No automated test yet.
<!-- file: prose.md -->
shared/ names SpecItOut's commands; VibeItOut's copy is renamed only in its release (ADR-PLUG-4). Templates
keep `sio` because SpecItOut's init and VibeItOut's graduation write them into SpecItOut repositories.
Policy guard patterns such as `\bsio-docs\s+release\b` become `\bvio-docs\s+release\b`.
