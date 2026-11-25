# shared/

Files that both SpecItOut and VibeItOut ship, once. This folder is laid out like a plugin: `../build.py` adds
`shared/<path>` to the staged SpecItOut and VibeItOut plugins as `<path>`, in `release/` only — never into the
`SpecItOut/` or `VibeItOut/` source folders. This README is not shipped. SIO-Vault gets nothing from here.

- **Each file has one home.** A path that exists both here and in a plugin folder fails the build.
- **`policies/registry.json` is merged, not copied.** It holds the shared policy topics; each plugin's own
  `policies/registry.json` holds only its own topics, and may `extend` a shared topic with guard patterns. The
  released registry has both (`origin: shared` / `specitout` / `vibeitout`).
- **Sharing a file** that one plugin has: `git mv SpecItOut/<path> shared/<path>` (and delete the other plugin's
  file, if it has one). To make a shared file plugin-specific, move it back into that plugin's folder.
- A change here changes both plugins, so both need a version bump.

The Python runtime (`lib/specitout`) is not here: it lives in `../runtime` and each plugin's build bundles it.
