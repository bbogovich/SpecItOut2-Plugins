# Native Linux

**UI.** GTK 4 (with libadwaita where the app targets GNOME) through a memory-safe binding — Rust
(gtk4-rs) by default — or Qt under `impl-qt`. GTK and libadwaita are LGPL: link dynamically, never
vendor them into a static binary.

**Layout.** Follow the XDG base directories (`$XDG_CONFIG_HOME`, `$XDG_DATA_HOME`, `$XDG_CACHE_HOME`);
an application ID in reverse-DNS form used for the desktop file, D-Bus name and icon.

**Distribution.** Flatpak first (a manifest in the repository), with the narrowest sandbox permissions a
requirement needs; distribution packages only on request. Services run as systemd user units.

**Build.** `cargo` (Rust) or Meson (C); warnings are errors; the core crate or library has no GTK
dependency and is tested headless.
