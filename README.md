# SpecItOut Plugins

One repository, three Claude Code plugins (free, MIT) and the Python runtime they share. They change together,
so they live and version together; each plugin is still self-contained once built (its runtime is bundled).

| Folder | Plugin | Enable |
|---|---|---|
| `SIO-Vault/` | `sio-vault` — the knowledge vault for every session: vault policies at session start, `sio-vault`/`vg`, `vault-policy`, vault skills and agents. **Sole owner of everything vault.** | Globally (user scope) |
| `SpecItOut/` | `specitout` — the spec-driven lifecycle: `sio`, `sio-docs`, `sio-policy`, `sio-delegate`, `sio-cost`, skills, agents, policy guard, implementation templates | Per project |
| `VibeItOut/` | `vibeitout` — the prototype workflow: planning (`vibe-plan`), queue run control, documents as built, graduation | Per project |
| `shared/` | Files SpecItOut and VibeItOut both ship (launchers, clients, guard, hooks, templates, shared policies), laid out like a plugin; added to both only in the release | — |
| `runtime/` | The Python source (`specitout` package: vault, issues, spec, docs clients) and its tests | — |

SpecItOut and VibeItOut require SIO-Vault.

## Build

```bash
./build.sh        # = python3 build.py: stage, generate, bundle runtime/, test, validate → release/<plugin>/<version>/
(cd runtime/tests && python3 -m unittest discover -p 'test_*.py')
```

The plugin folders hold **sources only**: each plugin's own files, once. Nothing is generated or copied into
them. `build.py` assembles each plugin in `release/.staging/` — its own files, plus `shared/` for SpecItOut and
VibeItOut (never SIO-Vault, which stands alone), the bundled runtime (`lib/specitout`) and the generated skills and
agents — runs its build step and tests there, drops `tests/` and the build script, validates, and only when all
three pass moves them to `release/<plugin>/<version>/` (git-ignored). `release/<plugin>/current` links to the
version just built; `release/.claude-plugin/marketplace.json` (from `marketplace.json` here) lists those versions.

A file both SpecItOut and VibeItOut need lives once in `shared/` (see `shared/README.md`); a plugin file that is
also in `shared/` fails the build. A plugin whose contents changed needs a new version in its `plugin.json`: the
build refuses to overwrite a released version with different contents (installs are cached by version).
The SpecItOut tests use the format examples in `../Proposals/NewFormats` (override with `SPECITOUT_EXAMPLES`).

## Install

```bash
./build.sh
claude plugin marketplace add <path>/SpecItOut-Plugins/release
claude plugin install sio-vault@specitout-plugins --scope user
# per project, in <project>/.claude/settings.json:
#   { "enabledPlugins": { "specitout@specitout-plugins": true } }   (or vibeitout@specitout-plugins)
claude plugin update sio-vault@specitout-plugins   # after a rebuild with a new version
```
