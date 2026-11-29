---
id: R-DOCS-027
title: Specification client (sio spec)
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 27
hash: 3215b18c948c
source: [F-DOCS-11]
constrained_by: [A-DOCS-6]
reverse_engineered: true
---

C1: `sio spec` MUST take the specification's compiled `docs/` folder from `--spec`, else `SPECITOUT_SPEC`, else the `spec` key of the project's `.specitout/sdd.json` (default `../SpecItOut-Specification/docs`), and refuse a folder without `meta/change-history.md`.
C2: `sio spec version` MUST return `{"version": <VERSION beside docs/>, "spec": <path>}`.
C3: `sio spec changes FROM TO` MUST refuse versions that are not `major.minor.patch` and a FROM newer than TO, select the change-history rows in (FROM, TO] compared numerically, and return those versions and the union of their pages, each with `title`, `status`, `spec_version` and its revision rows in the range, a missing page flagged `missing`.
C4: `sio spec pages [--area A]` MUST return each page with `path`, `area` (its first folder), `title`, `status`, `spec_version` and the requirement IDs of its headings, without page bodies.
C5: `sio spec page PATH [--section R-ID]` MUST refuse a path outside the folder or absent (`no such page in the specification: <path>`), take the section from an anchor `#r-…-nnn` when none is given, and return the section from its `### <R-ID>` heading up to the next heading of level one to three or `---` line, ignoring fenced code.
C6: `sio spec requirement R-ID` MUST return the first page's block for it, or fail with `requirement <R-ID> is not defined anywhere in the specification`.
C7: `sio spec search TERM [--area app|process|meta]` MUST return up to 50 matching pages, most hits first, each with its hit count and up to five matches (heading and line, cut at 200 characters), without page bodies.
C8: `sio spec references` MUST list the `references` entries of `.specitout/sdd.json` — `{"name", "spec", "version"}`, `spec` being the path of the reference's `docs/` — with `path`, `present` and `valid_name` (`[A-Z][A-Za-z0-9]*`), and a `legacy_dependencies` notice when the manifest still has the provisional `dependencies` key.
C9: A reference specification MUST be read with `--ref <Name>` or a `<Name>:` prefix on the requirement or page; a prefix contradicting `--ref`, or a reference name combined with `--spec`, MUST exit 2; an unknown name MUST fail naming the declared names, and a missing reference MUST fail naming its path.
C10: Every `sio spec` command MUST print one JSON document on standard output, exiting 1 with `{"error": …}` on a client error and 2 on a usage error.
