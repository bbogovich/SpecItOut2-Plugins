---
id: R-ISSUE-008
title: Creation and approval gates
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 7ea774c7a3ad
source: [F-ISSUE-3]
requires: [R-ISSUE-009]
constrained_by: [A-ISSUE-3]
order: 8
reverse_engineered: true
---

C1: The issue client MUST refuse an empty or multi-line title.
C2: The issue client MUST refuse an implementation issue created without a spec reference, except a `bug`.
C3: The issue client MUST open an issue a person files at `triage`, and one an agent files at `under-review`, except that in an implementation project an agent's `bug` opens at `triage` and an agent's issue with an `implemented-by` link opens at `implemented`.
C4: The issue client MUST accept at most one lifecycle label at creation, and only as a move from the starting label allowed by the rules of `issues label --set`.
C5: The issue client MUST refuse `ready` at creation for an issue with an empty body.
C6: The issue client MUST refuse `approved` from any `agent:` actor.
C7: In an implementation project, the issue client MUST refuse `approved` from any actor unless the issue's current lifecycle label is `in-review`.
C8: The issue client MUST let an agent set `applied` only from `approved`, and `verified` only from `approved` or `implemented`.
C9: The issue client MUST refuse `implemented` on an issue with no `implemented-by` link.
C10: The issue client MUST refuse an `implemented-by` link whose target is not 7 to 40 lowercase hex digits.
C11: The issue client MUST NOT move a `bug` to `diagnosed`, `spec-gap`, `ready`, `in-progress`, `in-review`, `implemented`, `approved`, `verified` or `spec-drift` until it has a spec reference and at least one comment.
<!-- file: TC-1.md -->
---
id: TC-1
title: Spec references at creation
verifies: [C2]
---

`runtime/tests/test_issues_local.py` `TestEnforcement.test_implementation_issue_requires_spec_ref`, `test_bug_may_be_filed_without_spec_ref`.
<!-- file: TC-2.md -->
---
id: TC-2
title: Bug diagnosis
verifies: [C11]
---

`runtime/tests/test_issues_local.py` `TestEnforcement.test_bug_cannot_pass_diagnosis_without_spec_ref`, `test_bug_cannot_pass_diagnosis_without_analysis_comment`, `test_bug_diagnosis_with_refs_and_analysis`.
<!-- file: TC-3.md -->
---
id: TC-3
title: Human-only approval and after-approval labels
verifies: [C6, C8]
---

`runtime/tests/test_issues_local.py` `TestEnforcement.test_agent_cannot_approve_human_can`, `test_agent_cannot_reach_verified_without_approval`; `runtime/tests/test_issues_spec22.py` `TestImplementedLabel.test_an_agent_may_verify_from_implemented`.
<!-- file: TC-4.md -->
---
id: TC-4
title: Starting label and labels at creation
verifies: [C3, C4, C5]
---

`runtime/tests/test_issues_priority.py` `TestStartState` (all); `runtime/tests/test_issues_spec22.py` `TestStartingLabel` (all); `runtime/tests/test_issues_local.py` `TestEnforcement.test_lifecycle_label_cannot_be_added_as_topical_or_set_at_creation`.
<!-- file: TC-5.md -->
---
id: TC-5
title: Approved only from in-review
verifies: [C7]
---

`runtime/tests/test_issues_spec22.py` `TestApprovedOnlyFromInReview` (all), `TestApprovedInASpecificationProjectIsUnchanged.test_human_approves_from_under_review`, `TestCli.test_the_verification_clauses_through_the_cli`.
<!-- file: TC-6.md -->
---
id: TC-6
title: Implemented needs a commit link
verifies: [C9, C10]
---

`runtime/tests/test_issues_spec22.py` `TestImplementedLabel.test_implemented_without_a_link_is_refused`, `test_implemented_with_a_link_is_accepted`, `TestStartingLabel.test_an_implemented_by_link_must_name_a_commit`.
<!-- file: TC-7.md -->
---
id: TC-7
title: Titles
verifies: [C1]
---

No automated test yet. Check: `sio issues create --title '' …` and a title containing a line feed both exit 1 (`a title is required`, `a title must be a single line`).
<!-- file: prose.md -->
The gates live in the client, so the CLI, the HTTP API and a forge edit (R-ISSUE-025.C5) all meet them.
An agent's issue waits for a person at `under-review`; an agent that files a complete issue (what to do, how
to tell it is done, its spec references) may file it at `ready` instead, which saves a review pass with
nothing to decide. To accept an `under-review` implementation issue, a person moves it to `ready`:
`approved` there means only a change signed off after `in-review`.

Migrated from R-ISSUE-008 of the earlier specification (SRC-17). As built, an agent's issue opens at
`under-review`, not `ready` as the earlier item said; its `spike` rule was not built.
