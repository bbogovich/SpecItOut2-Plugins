---
id: F-VIBE-1
title: Create a prototype repository
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 1
source: [SRC-14, SRC-11, SRC-18]
reverse_engineered: true
hash: 764c8dca0a42
---

G1: A developer starting a prototype needs one repository where the code and its documents live side by side from the first prompt, set up without hand configuration.
C1: The developer, or the vibe-init skill, creates a prototype with `vio init --name N --layout prototype --dir D`, choosing an implementation kind, language, platform and template.
C2: The command first shows a dry-run plan of the branches and files it would write, and writes only with `--apply`.
C3: The new repository holds the code on `main`, the documentation tiers on an orphan `docs` branch checked out as the worktree `../N.docs`, and an orphan `issues` branch for the issue history.
C4: A design tier is included when the product has a user interface, decided from the implementation kind unless the developer says `--design yes` or `--design no`.
C5: A paragraph describing the product, given with `--description`, is kept verbatim as the source SRC-1.
C6: The repository is ready for a Claude Code session: VibeItOut enabled in its settings, the commands it needs allowed, and a CLAUDE.md section saying where code and documents live.
C7: A repository on GitHub gets a workflow that publishes the documentation site to GitHub Pages from the `docs` branch.
AC1: `vio init` without `--apply` creates no folder and lists `.specitout/sdd.json` among the main files and `.specitout/docs.json` and `definition/sources/SRC-1.md` among the docs files.
AC2: After `--apply`, the repository has exactly the branches `main`, `docs` and `issues`, and the result reports `docs_check: "OK"`.
AC3: A `cli`, `library` or `service` prototype has the tiers `definition`, `specification`, `implementation`; with `--design yes` they are `definition`, `design`, `specification`, `implementation`.
AC4: A second `vio init` over the same directory exits 1 and writes nothing.
A1: F-VIBE-2 (adoption runs the same initialization on an existing repository).
