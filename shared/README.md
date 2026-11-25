# shared/

Files that both SpecItOut and VibeItOut ship. This folder is laid out like a plugin: `shared/<path>` is
copied to `SpecItOut/<path>` and `VibeItOut/<path>` by `../sync_shared.py`, which `../build.sh` runs first.
This README is not copied.

- **Edit here, never in a plugin.** Each plugin's `shared.json` lists its copies with their hashes; the sync
  and the plugin builds refuse a copy that was edited in place.
- **`policies/registry.json` is merged, not copied.** It holds the shared policy topics; each plugin's
  `policies/registry.json` keeps its own topics (`origin: specitout` / `vibeitout`) beside them (`origin:
  shared`), and may `extend` a shared topic with its own guard patterns.
- **Adding a file** that both plugins need: move it here (`git mv SpecItOut/<path> shared/<path>`), delete the
  VibeItOut copy, and run `../build.sh`. Removing a file from here removes its copies at the next sync.
- A change here changes both plugins, so both need a version bump.

The Python runtime (`lib/specitout`) is not here: it lives in `../runtime` and each plugin's build bundles it.
