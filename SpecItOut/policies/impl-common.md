# Implementation projects: common rules

Applies to every implementation repository. The project's choices are recorded in `.specitout/sdd.json`
under `implementation`: `kind` (app, library, cli, service, other), `language`, `platforms`,
`framework`, `targets`, `dependencies`, `template`, and `profiles` — the policy topics that govern its
source. The guard asks for each profile before the first source edit.

**Structure.** Domain logic lives in a core module with no UI, platform or I/O framework imports, so it
is tested without a display, a network or a device. UI, CLI and service layers are thin adapters over
it. Tests mirror the source tree. The bootstrap template sets this up; keep it.

**Initialization** asks, in order: kind; language; platforms (Windows, macOS, Linux, iOS/iPadOS, Android,
web, or cross-platform with a hosting framework — Electron, Positron, Qt, or other); targets where the
kind has them (desktop, tablet, mobile, cli, service); expected dependencies, each judged under
`dependencies`. `sio templates match` proposes a template; "other" gives a generic repository. Profiles
follow from the answers (kind, language, platform, framework); a template marked `verified: false` was
never built where it was written, so its first build is checked before any feature work. A library always gets
the library, its test suite, and a reference application with its own integration tests (`impl-library`). Every answer goes into
the manifest, and a later change to it is a recorded decision, not an edit.

**Work.** One issue, one `issue/<n>` branch; tests first; never merge red. The implementation site
lives on the `docs` branch, checked out as the worktree `../<name>.docs`. Each implemented requirement
is recorded with `sio-docs ledger record` (see `docs-sites`); each task's model and token cost with
`sio-cost record` (see `delegation`).

**Builds** are reproducible from a clean clone with the commands in the project's README and
CLAUDE.md. Warnings are errors. Lockfiles are committed for every package manager in use.

**Releases** follow semantic versioning of what users see: the app's behaviour, the library's public
API, the CLI's flags and output, the service's interface.
