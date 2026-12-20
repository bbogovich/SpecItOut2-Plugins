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
<!-- file: TC-1.md -->
---
id: TC-1
title: Refused at ready, through a requirement
verifies: [C1, C2, C3, C4, C5]
---

`runtime/tests/test_issues_tiers.py`: a prototype fixture whose docs worktree has a design tier naming `swiftui` with `SCR-X-01` (no mockup) and a specification with `R-X-001` (`design: [SCR-X-01.E2]`). `issues create --type feature --spec-ref R-X-001 --label ready` exits 1 with the message of C4 naming `SCR-X-01 (via R-X-001)`, details `mockups_missing` and `pack`, and no issue file is written; `issues create` at `triage` succeeds, and `issues label --set ready` on it is refused with the labels unchanged. A spec-ref `SCR-X-01` directly gives `via` null; `Other:SCR-X-01` is ignored.
<!-- file: TC-2.md -->
---
id: TC-2
title: Refused at the queue, all or nothing
verifies: [C3, C5, C8]
---

`runtime/tests/test_issues_queue.py`: two `ready` issues, the second citing a screen without a mockup (it reached `ready` before the pack was named); `issues enqueue 1 2 --action implement --plan` and the same without `--plan` are refused, and the queue file is unchanged; the same call through the HTTP API returns the same error.
<!-- file: TC-3.md -->
---
id: TC-3
title: No gate without a pack, with an exemption, or without the library
verifies: [C6, C7]
---

`runtime/tests/test_issues_tiers.py`: with no `mockups` key, with `mockup: none — reason` on the screen, with a `.mockitdown` file in its folder, with the screen retired, and in a project with no design tier, the creation at `ready` and the enqueue succeed; with the documents library made unimportable, they succeed and the result carries `design_gate` starting `unavailable:`.
<!-- file: prose.md -->
The developer decided that a screen with neither a mockup nor an exemption refuses `ready` and the queue for
the issues that cite it, and that the refusal names the screens (issue #6). An issue cites a screen directly
(vibe-flow puts the design items a requirement implements among the issue's spec-refs) or through a
requirement's `design:` key; both are followed, so an issue that cites only its requirement is still gated.

There is no `--allow-red`-style override. `--allow-red` lets a developer run features past a code-health
signal for one run, leaving nothing behind; a mockup gate with such a flag would recreate the silent hole the
issue reports. The exemption is the override: it is a one-line reason recorded on the screen, visible on the
site and to the design audit.

The gate lives in the issue operations rather than in the skills, so no path around it exists: the CLI of
both plugins and the app's HTTP API all call the same functions. It reads the documents with the shared
library the plugins ship beside the issue client (`lib/sio_tiers.py`, `lib/sio_pages.py`); the client stays
usable, and says the gate was not applied, where that library is not present. Entries already planned before
a pack was named are not cancelled: the gate applies to new transitions, and `check` already fails on the
screens themselves.
