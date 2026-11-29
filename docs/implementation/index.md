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

See [Architecture](architecture/index.md) for one page per area, and [Requirements status](requirements-status.md)
for the version of each requirement implemented (the ledger).
