---
id: F-VIBE-8
title: Graduate a prototype into SpecItOut
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 8
source: [SRC-14, SRC-18]
reverse_engineered: true
hash: a539500300a0
---

G1: When the prototype has shown what the product is, the developer rebuilds it as a product under SpecItOut, using the prototype as evidence rather than copying it.
C1: `vio graduate --check` lists every readiness condition a tool can decide, with which pass and which fail.
C2: `vio graduate --freeze` tags the code, the documents and the issues at the definition version, records known gaps and a health snapshot, and makes the prototype read-only.
C3: `vio graduate --to DIR --name N --layout federated|consolidated|standalone` initializes the SpecItOut repositories with the SpecItOut plugin enabled, a `Proto` reference to the frozen prototype, and sources SRC-1 to SRC-3 (and SRC-4 with a design tier) pointing at its tiers.
C4: Freezing and initializing show a dry run first and write only with `--apply`.
C5: Graduating is the developer's decision; the vibe-graduate skill confirms and records it, and never starts on its own.
AC1: On a prototype with no requirements, `--check` reports "every requirement has a test case" as failing and `ready: false`.
AC2: `--freeze --apply` creates the tags `proto-v<definition version>`, `proto-v<definition version>-docs` and, with an issues branch, `proto-v<definition version>-issues`; afterwards `vio run play` and a second freeze exit 1.
AC3: After `--to … --layout federated --apply`, each new repository's manifest has a `Proto` reference naming the freeze tag, the review preset `fast-track`, and the known gaps under `graduated_from`.
