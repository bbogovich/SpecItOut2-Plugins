---
id: R-VIBE-019
title: Initializing the SpecItOut repositories
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 19
source: [F-VIBE-8]
requires: [R-VIBE-018]
constrained_by: [ADR-VIBE-4]
reverse_engineered: true
hash: e4a319587178
---

C1: `vio graduate --to` MUST require `--name` and `--layout`, and MUST fail with exit code 2 without them.
C2: `vio graduate --to` MUST be refused unless the run state is frozen and its tag exists ("freeze the prototype first: vio graduate --freeze --apply").
C3: It MUST run SpecItOut's `scripts/lifecycle.py init` with `--name`, `--layout`, `--dir` and `--design yes` exactly when the frozen record has a design version (else `--design no`), passing `--impl-kind`, `--lang`, `--platform`, `--framework`, `--targets`, `--deps` and `--template` through, and `--apply` only when given; a failure MUST be a refusal.
C4: Without `--apply` it MUST write nothing and print the plan (`layout`, `repositories`, the `Proto` reference, `sources`) with SpecItOut's own dry-run output.
C5: With `--apply`, each new repository's manifest MUST get the reference `Proto` (relative `repository`, `tag`, `docs`, `docs_tag`, `spec`, `version`, `definition_version`, and `design_version` with a design tier) in place of any earlier `Proto`, `graduated_from` (`prototype`, `tag`, `docs_tag`, `issues_tag`, `known_gaps`, `health`) and `review.preset: "fast-track"`.
C6: With `--apply`, each new repository's `.claude/settings.json` MUST enable `specitout@specitout-plugins`.
C7: With `--apply`, it MUST write in the new definition repository `definition/sources/SRC-1.md` (definition), `SRC-2.md` (specification), `SRC-3.md` (implementation site and code) and, with a design tier, `SRC-4.md` (design), each naming the prototype's repository, branch, tag and path, and MUST be refused when one of them exists.
