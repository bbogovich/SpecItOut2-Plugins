---
id: R-ISSUE-032
title: Ready and the queue refuse screens without a mockup
status: active
version: 0.8.0
rev: 0
page: ISSUE.1
slot: reqs
order: 32
hash: f7c0e2c973bf
source: [F-ISSUE-10]
constrained_by: [A-ISSUE-2, A-ISSUE-7]
requires: [R-ISSUE-008, R-ISSUE-016, R-DOCS-030]
---

C1: The issue client MUST find the project's design tier through its manifest: the first tier in `tiers` whose repository (`repository`, default the project) has a `.specitout/docs.json` with a tier built from page plans (`"pages": "plans"`) that has a `screens` collection; requirements are read from the tier of that file, or of another tier's file, whose collection holds `R-` items.
C2: The screens an issue cites MUST be the bases of its spec-refs that are `SCR-` or `DLG-` items of the design tier, and the `SCR-`/`DLG-` bases in the `design` front matter of each requirement its spec-refs name (a clause citation such as `DLG-X-02.E3` citing `DLG-X-02`); a reference qualified by another project's name (`Lib:SCR-…`) MUST be ignored.
C3: When the design tier names a mockup pack (R-DOCS-030.C1), the issue client MUST refuse, for an implementation issue, `issues create … --label ready`, `issues label --set ready` and `issues enqueue … --action implement` with or without `--plan`, while a screen it cites is not retired or removed and has neither a mockup nor an exemption (R-DOCS-030.C2, C3).
C4: The refusal MUST exit 1 with the error `issue #<n> cites screens with neither a mockup nor an exemption: <ID> (via <R-ID>), …; draw each in the <pack> pack or exempt it (vio-docs mockups exempt <ID> --reason "…" --issue <n>), then retry — nothing was changed` (`the new issue` in place of `issue #<n>` at creation) and the details `mockups_missing` (a list of `{"issue", "screen", "via"}`, `via` null for a direct citation) and `pack`.
C5: A refused creation MUST create no issue, a refused label MUST leave the labels unchanged, and a refused enqueue MUST queue no issue of the batch (R-ISSUE-016.C3), the details listing the screens of every refused issue.
C6: When the design tier names no pack, or the project has none, the client MUST refuse nothing on this account.
C7: When the design tier exists but the documents library cannot load it, the client MUST refuse nothing on this account and MUST add `"design_gate": "unavailable: <reason>"` to its result.
C8: No flag MUST bypass the refusal; the gate MUST be made by the issue operations, so `vio issues`, `sio issues` and the HTTP API refuse alike.
