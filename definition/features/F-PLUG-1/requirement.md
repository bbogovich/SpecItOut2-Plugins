---
id: F-PLUG-1
title: Build and release the plugins with one command
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 1
source: [SRC-12, SRC-14, SRC-17]
reverse_engineered: true
hash: 631907d14bc4
---

G1: A developer of the plugins needs one command that turns the sources of three plugins into installable, tested releases, without ever shipping a changed plugin under a version that was already released.
C1: The developer builds all three plugins (SIO-Vault, SpecItOut, VibeItOut) with `./build.sh` (or `python3 build.py`).
C2: The build runs the repository's own tests, each plugin's build step and each plugin's tests against the staged plugin, and validates the result with `claude plugin validate --strict` when `claude` is installed.
C3: Each plugin is released into `release/<plugin>/<version>/`, with `release/<plugin>/current` pointing at the version just built.
C4: The build writes `release/.claude-plugin/marketplace.json`, so `release/` is the `specitout-plugins` marketplace Claude Code installs from.
C5: A released version is never overwritten: rebuilding unchanged sources keeps it, and changed sources under the same version fail the build.
AC1: After `./build.sh` exits 0, `release/<plugin>/current` of each plugin links to the version in its `.claude-plugin/plugin.json`, and the marketplace lists `./<plugin>/<version>` as each plugin's source.
AC2: When any test, build step or validation fails, the build exits 1 and no folder under `release/<plugin>/` is added or changed.
AC3: Changing one shipped file without bumping that plugin's version makes the build exit 1 with a message to bump the version in its `plugin.json`.
AC4: Running the build twice on unchanged sources reports every plugin `unchanged` the second time.
A1: F-PLUG-2 (what goes into each staged plugin), F-PLUG-8 (the generated agents and skills).
