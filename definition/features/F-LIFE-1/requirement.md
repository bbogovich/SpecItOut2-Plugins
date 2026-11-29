---
id: F-LIFE-1
title: Place a product's tiers with sio init
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-6, SRC-4, SRC-15, SRC-17, SRC-18]
reverse_engineered: true
hash: 9938e87c715c
---

G1: A developer starting a SpecItOut product needs its definition, design, specification and implementation placed in repositories with working manifests and sites, without assembling them by hand.
C1: The developer places every tier with one command, `sio init`, choosing a layout: `federated` (a repository per tier), `consolidated` (the document tiers together, the code apart), `standalone` (every tier with the code) or `custom` (one `--group` per repository).
C2: A product with a user interface gets a design tier; a library, CLI or service gets none unless asked (`--design auto|yes|no`).
C3: Several products can share one existing design repository (`--design-repo`), each product's definition becoming one of its upstreams.
C4: The command shows a dry run of every file it would write and changes nothing until `--apply`.
C5: A project brief given at init (`--brief`) is ingested into the new definition as the first source batch.
C6: The `sdd-init` skill interviews the developer for the name, layout, UI and implementation answers before running the command.
AC1: `sio init --name Acme --layout consolidated --dir D --design yes --apply` creates `D/Acme-Specification` holding the definition, design and specification tiers, and `sio-docs check` passes in it.
AC2: Without `--apply`, the command prints `"dry_run": true` with the files it would write, and the directory is unchanged.
AC3: A second `sio init` that would declare a tier an existing manifest already declares is refused, and nothing is written.
AC4: A library initialized with the default `--design auto` has no `design/` folder and no `design` kind in its manifest.
