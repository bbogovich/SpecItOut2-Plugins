---
id: R-ISSUE-032.CR-1
target: R-ISSUE-032
kind: revision
version: 0.10.1
date: 2026-12-20
issue: "#29"
summary: "as built (#29): the runner's own moves are not gated (C9); a refused batch names every issue (C10); tests named"
from: f7c0e2c973bf
to: ea4c6c333582
---

## Clauses

@ C9 insert after C8
+ The gate MUST NOT refuse the queue runner's own state changes, so that no run is stranded: `queue start`, `finish`, `dispatch` and `cancel` are not gated; the run that holds an issue's active queue entry (`--run`, `SPECITOUT_RUN`, `X-SpecItOut-Run`) MAY set `ready` (a review finishing with `--outcome ready`, or a build put back); `issues label --set ready` on an issue already at `ready` is not a move; and an entry planned before the pack was named stays planned and MAY be dispatched.
@ C10 insert after C9
+ A refused batch MUST name every refused issue in one message (`issues #<a>, #<b> cite screens with neither a mockup nor an exemption: #<a>: <ID> (via <R-ID>), …; #<b>: …; draw each …, then retry — nothing was changed; no issue in this batch was queued`), and a PATCH of an issue's label through the HTTP API MUST carry `design_gate` in its response as C7 says.

## Files

```diff
--- a/TC-1.md
+++ b/TC-1.md
@@ -6,2 +6,2 @@
 
-`runtime/tests/test_issues_tiers.py`: a prototype fixture whose docs worktree has a design tier naming `swiftui` with `SCR-X-01` (no mockup) and a specification with `R-X-001` (`design: [SCR-X-01.E2]`). `issues create --type feature --spec-ref R-X-001 --label ready` exits 1 with the message of C4 naming `SCR-X-01 (via R-X-001)`, details `mockups_missing` and `pack`, and no issue file is written; `issues create` at `triage` succeeds, and `issues label --set ready` on it is refused with the labels unchanged. A spec-ref `SCR-X-01` directly gives `via` null; `Other:SCR-X-01` is ignored.
+`runtime/tests/test_issues_design_gate.py`: a prototype fixture whose docs worktree has a design tier naming `swiftui` with `SCR-X-01` (no mockup) and a specification with `R-X-001` (`design: [SCR-X-01.E2]`). `issues create --type feature --spec-ref R-X-001 --label ready` exits 1 with the message of C4 naming `SCR-X-01 (via R-X-001)`, details `mockups_missing` and `pack`, and no issue file is written; `issues create` at `triage` succeeds, and `issues label --set ready` on it is refused with the labels unchanged. A spec-ref `SCR-X-01` directly gives `via` null; `Other:SCR-X-01` is ignored.
--- a/TC-2.md
+++ b/TC-2.md
@@ -3,5 +3,5 @@
 title: Refused at the queue, all or nothing
-verifies: [C3, C5, C8]
+verifies: [C3, C5, C8, C10]
 ---
 
-`runtime/tests/test_issues_queue.py`: two `ready` issues, the second citing a screen without a mockup (it reached `ready` before the pack was named); `issues enqueue 1 2 --action implement --plan` and the same without `--plan` are refused, and the queue file is unchanged; the same call through the HTTP API returns the same error.
+`runtime/tests/test_issues_design_gate.py`: two `ready` issues, the second citing a screen without a mockup (it reached `ready` before the pack was named); `issues enqueue 1 2 --action implement --plan` and the same without `--plan` are refused, and the queue file is unchanged; the same call through the HTTP API returns the same error.
--- a/TC-3.md
+++ b/TC-3.md
@@ -6,2 +6,2 @@
 
-`runtime/tests/test_issues_tiers.py`: with no `mockups` key, with `mockup: none — reason` on the screen, with a `.mockitdown` file in its folder, with the screen retired, and in a project with no design tier, the creation at `ready` and the enqueue succeed; with the documents library made unimportable, they succeed and the result carries `design_gate` starting `unavailable:`.
+`runtime/tests/test_issues_design_gate.py`: with no `mockups` key, with `mockup: none — reason` on the screen, with a `.mockitdown` file in its folder, with the screen retired, and in a project with no design tier, the creation at `ready` and the enqueue succeed; with the documents library made unimportable, they succeed and the result carries `design_gate` starting `unavailable:`.
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: The runner is not stranded
+verifies: [C9]
+---
+
+`runtime/tests/test_issues_design_gate.py` (`TestRunnerNotStranded`): an issue enqueued (run `run-1`) and an issue planned before the pack was named; the pack is then named and a screen is missing. `queue start`, `label --set in-progress` and `--set ready` with `--run run-1`, and `queue finish` succeed; a review run finishes with `--outcome ready` and the issue then cannot be enqueued for `implement`; `dispatch` starts the planned entry; `label --set ready` on an issue already at `ready` is accepted.
```
