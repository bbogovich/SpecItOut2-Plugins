# Rust

Applies to every Rust crate in an implementation project: CLIs, libraries, services, GUI apps and games.

**Toolchain.** Stable Rust only; `rust-version` (MSRV) is set in every `Cargo.toml` and raised only by a
recorded decision. Edition 2021 unless the template says otherwise. `cargo fmt --check` and
`cargo clippy --all-targets -- -D warnings` are part of the build; `unsafe_code = "forbid"` in `[lints]`,
and any exception lives in one small module whose `// SAFETY:` comments state each invariant.

**Layout.** A workspace when the project has a UI or a server: a `core` crate with no UI, engine,
framework or async-runtime dependency, and thin adapter crates or binaries over it. Libraries use Cargo's
native layout — `src/` (unit tests inline), `examples/reference.rs` (the reference application) and
`tests/` (integration tests against the public API only). Never name a crate `core` or `std`.

**Dependencies.** Each crate is judged under `dependencies` before it is added, with its transitive tree
read from `cargo tree`. Direct dependencies are pinned with `=` exact versions when the crate is pre-1.0
or the template says so (Axum, egui, macroquad); otherwise a caret range is acceptable because
`Cargo.lock` is committed for every crate, libraries included. Default features are switched off where
the crate allows it, and only the features used are enabled. `cargo deny check` with the template's
`deny.toml` (licence allowlist without GPL, RustSec advisories, unknown sources) runs in CI and before
each release; `cargo audit` is the quick local check. No git or path dependencies outside the workspace.

**Errors and panics.** Libraries return typed errors (an enum implementing `std::error::Error`) and never
print, exit or panic on bad input; `unwrap` and `expect` are for tests and for invariants stated in a
comment. Binaries map errors to exit codes at the top of `main`. Prefer `thiserror`-free hand-written error
enums until a crate's error surface is large enough to justify the dependency.

**Async.** Only services use an async runtime (Tokio); a core crate stays synchronous so it is testable
without one. No blocking calls on runtime threads: use `spawn_blocking`.

**Builds.** `--locked` on every CI build and test. Release profiles use `lto = "thin"`; a binary that
must be small also sets `codegen-units = 1` and `panic = "abort"`. Cross-compiling and platform code go
through `cfg` attributes in per-platform files, never scattered inline.
