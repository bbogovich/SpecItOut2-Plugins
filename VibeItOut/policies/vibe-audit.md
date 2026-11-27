# Audits, health and refactoring

## Cadence

An audit is due every `health.audit_every` completed issues (default 10), whenever `vio health` turns
amber or red, before graduation, and on request. `vibe-audit` runs the auditors as parallel
subagents (`design-auditor` only when the prototype has a design tier); each commits its own fixes with
`vio commit`. Afterwards, `vio health --mark-audit`.

## vio health

Deterministic, language-neutral signals from git and the files: issues since the last audit and the last
refactor, churn hot spots, files over the size limit, duplicated blocks (normalized-line hashing),
TODO/FIXME markers, the test-file ratio, suspect citations, items with many change records, requirements
without a test case, and source files no `Spec-Ref` commit has touched. Thresholds: `health.thresholds` in the manifest — `"defaults"`, or
an object overriding keys such as `large_file_lines`, `dup_amber`, `todo_amber`, `test_ratio_min`,
`unstable_changes`, plus `large_file_limits` (`{"<glob>": lines}`, a larger limit for files that are large by
nature, such as generated data or per-theme stylesheets; the largest matching limit wins). **Amber**: something to clean up. **Red**: clean up before adding features.

## The auditors

| Agent | Fixes directly | Files |
|---|---|---|
| definition-auditor | duplicates merged, vague criteria sharpened, missing `requires`, wording | questions for the developer |
| design-auditor | stubs filled from the built app, missing screens and flows, callouts, coverage gaps, relations | questions for the developer |
| specification-auditor | clause precision, prose against clauses, missing test cases, cycles, A-/M- gaps | spec-sync issues where code and specification disagree |
| code-auditor | nothing | refactor issues |
| site-auditor | stale or missing module pages, broken citations, the build-and-run page | — |

Auditors correct documents with `editorial` or `clarification` records (`correction` when the meaning
was wrong). They never change what the product does: that takes a prompt.

## The completeness test (design)

For each feature with a UI, a use case that serves it; for each use case, a persona, a flow and its
screens; for each screen the app shows, a screen item with elements, states and a mockup; for each
screen, a use case that reaches it; error states and empty states designed. Each gap becomes an item or a
recorded gap. `vio-docs coverage --tier design` lists what a tool can see.

## The completeness test (specification)

For each module, an A- element; for each stored entity, an M- item; for each external interface and
configuration value, a clause; for each user-visible behaviour, a requirement with a test case; error
handling, limits and platforms specified. Each gap becomes a clause or a recorded gap.

## Refactor issues

Type `feature`, label `refactor`, priority `high`, spec-refs to the A- items concerned. The body names
what changes, why, which files, and the tests that guard the behaviour. A refactor is done when the
floors hold and also: the tests are unchanged and pass, no feature or requirement changed, the A- items
and implementation pages are updated, and it was committed with `vio commit --refactor`.
