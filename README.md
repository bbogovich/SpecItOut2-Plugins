# SpecItOut Plugins

One repository, three Claude Code plugins (free, MIT) and the Python runtime they share. They change together,
so they live and version together; each plugin is still self-contained once built (its runtime is bundled).

| Folder | Plugin | Enable |
|---|---|---|
| `VaultItOut/` | `vaultitout` — the knowledge vault for every session: vault policies at session start, `sio-vault`/`vg`, `vault-policy`, vault skills and agents. **Sole owner of everything vault.** | Globally (user scope) |
| `SpecItOut/` | `specitout` — the spec-driven lifecycle: `sio`, `sio-docs`, `sio-policy`, `sio-delegate`, `sio-cost`, skills, agents, policy guard, implementation templates | Per project |
| `VibeItOut/` | `vibeitout` — the prototype workflow: planning (`vibe-plan`), queue run control, documents as built, graduation | Per project |
| `runtime/` | The Python source (`specitout` package: vault, issues, spec, docs clients) and its tests | — |

SpecItOut and VibeItOut require VaultItOut.

## Build

```bash
./build.sh        # runtime/ → SpecItOut/lib → VibeItOut (copies) ; runtime/ → VaultItOut/lib ; tests ; validate
(cd runtime/tests && python3 -m unittest discover -p 'test_*.py')
```

Every path is relative to this repository. Copied files carry hashes (`VibeItOut/shared.json`,
`VaultItOut/shared.json`) so a local edit to a copy is refused. A plugin whose contents changed needs a new
version in its `plugin.json` (the build refuses otherwise) — installs are cached copies keyed by version.
The SpecItOut tests use the format examples in `../Proposals/NewFormats` (override with `SPECITOUT_EXAMPLES`).

## Install

```bash
claude plugin marketplace add <path>/SpecItOut-Plugins
claude plugin install vaultitout@specitout-plugins --scope user
# per project, in <project>/.claude/settings.json:
#   { "enabledPlugins": { "specitout@specitout-plugins": true } }   (or vibeitout@specitout-plugins)
claude plugin update vaultitout@specitout-plugins   # after a rebuild with a new version
```
