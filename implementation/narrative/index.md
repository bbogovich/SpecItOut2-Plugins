# SpecItOut Plugins — implementation

How the code on `main` of [SpecItOut2-Plugins](https://github.com/bbogovich/SpecItOut2-Plugins) realizes
the specification: modules, data flow, build and run, configuration, decisions taken in code and known
debt. Pages cite the A-, M- and R- items they realize.

## Repository

| Folder | Holds |
|---|---|
| `SpecItOut/`, `VibeItOut/`, `SIO-Vault/` | each plugin's own sources: manifest, scripts, skill and agent sources, policies, hooks, tests |
| `shared/` | files two plugins ship: the documents tool, lifecycle scripts, policies, templates, launchers |
| `runtime/` | the Python runtime bundled into each plugin as `lib/specitout`: vault, references, issues, hosts |
| `build.py`, `build.sh` | stage, generate, test, validate and release every plugin into `release/` (git-ignored; the marketplace) |

## Build and run

- Build: `./build.sh` (stages each plugin, runs its tests against the stage, and releases it)
- Test: `./build.sh && (cd runtime/tests && python3 -m unittest discover -p 'test_*.py')`
- Standard library only; Python 3.9+ for the plugins, 3.11+ to build this site (Zensical).
- `./build.sh` releases on success into `release/` (git-ignored). Its `SpecItOut/tests/test_policy_guard.py` needs an example
  specification: a `Specification` folder beside the repository, or `SPECITOUT_EXAMPLES=<folder holding Specification/>`
  (here `../Proposals/NewFormats`). Without one the build fails on that test, and a build in a clone elsewhere must set it.
- A build changes nothing when the sources match the last release (each `release/<plugin>/VERSION` is compared byte for byte); otherwise bump the plugin's version.
- Verified from a scratch clone (audit #23, after the module splits): all three plugins built and released with `SPECITOUT_EXAMPLES` set; `runtime/tests` run separately: 636 tests, OK (5 skipped), about eight minutes.

See [Architecture](architecture/index.md) for one page per area, and [Requirements status](requirements-status.md)
for the version of each requirement implemented (the ledger).
