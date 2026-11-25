# SpecItOut Plugins

One repository, three Claude Code plugins (free, MIT) and the Python runtime they share. They change together,
so they live and version together; each plugin is still self-contained once built (its runtime is bundled).

| Folder | Plugin | Enable |
|---|---|---|
| `SIO-Vault/` | `sio-vault` — the knowledge vault for every session: vault policies at session start, `sio-vault`/`vg`, `vault-policy`, vault skills and agents. **Sole owner of everything vault.** | Globally (user scope) |
| `SpecItOut/` | `specitout` — the spec-driven lifecycle: `sio`, `sio-docs`, `sio-policy`, `sio-delegate`, `sio-cost`, skills, agents, policy guard, implementation templates | Per project |
| `VibeItOut/` | `vibeitout` — the prototype workflow: planning (`vibe-plan`), queue run control, documents as built, graduation | Per project |
| `shared/` | Files SpecItOut and VibeItOut both ship (launchers, clients, guard, hooks, templates, shared policies), laid out like a plugin; copied into both by `sync_shared.py` | — |
| `runtime/` | The Python source (`specitout` package: vault, issues, spec, docs clients) and its tests | — |

SpecItOut and VibeItOut require SIO-Vault.

## Build

```bash
./build.sh        # shared/ → SpecItOut, VibeItOut ; runtime/ → each plugin's lib ; tests ; validate
(cd runtime/tests && python3 -m unittest discover -p 'test_*.py')
```

Every path is relative to this repository. A file both SpecItOut and VibeItOut need lives once in `shared/`
(see `shared/README.md`); edit it there. Copied files carry hashes (`SpecItOut/shared.json`,
`VibeItOut/shared.json`, `SIO-Vault/shared.json`) so a local edit to a copy is refused. A plugin whose contents changed needs a new
version in its `plugin.json` (the build refuses otherwise) — installs are cached copies keyed by version.
The SpecItOut tests use the format examples in `../Proposals/NewFormats` (override with `SPECITOUT_EXAMPLES`).

## Install

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins
claude plugin install sio-vault@specitout-plugins --scope user
# per project, in <project>/.claude/settings.json:
#   { "enabledPlugins": { "specitout@specitout-plugins": true } }   (or vibeitout@specitout-plugins)
claude plugin update sio-vault@specitout-plugins   # after a rebuild with a new version
```
