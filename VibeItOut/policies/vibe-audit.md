# Audits, health and refactoring

## Cadence

An audit is due when `vio health` reports `audit_due`: `health.audit_every` completed issues (default 10)
since the last, or code signals worse than at the last audit (`code_status`); document signals never make it
due. Also before graduation and on request. `vibe-audit` files one audit issue, gives its number to every
auditor and closes it at the end; none files its own. `code-auditor` only reads code, so it runs alongside
the others. The four that commit share one docs worktree, and `vio commit` builds and checks all of it: they
run one after another, definition, design (only with a design tier), specification, site, so that each sees the
corrections above it. Afterwards, `vio health --mark-audit`.

## vio health

Deterministic, language-neutral signals from git and the files: issues since the last audit and the last
refactor, churn hot spots, files over the size limit, duplicated blocks (normalized-line hashing; import lines are not counted, and files matching `dup_exclude` are left out),
TODO/FIXME markers, the test-file ratio, suspect citations, items with many change records, requirements
without a test case, and source files no `Spec-Ref` commit has touched. Only the code signals can turn it
red (failing tests, large files, duplication, TODOs); the document signals and an overdue audit are amber at most. Thresholds: `health.thresholds` in the manifest — `"defaults"`, or
an object overriding keys such as `large_file_lines`, `dup_amber`, `todo_amber`, `test_ratio_min`,
`unstable_changes`, plus `large_file_limits` (`{"<glob>": lines}`, a larger limit for files that are large by
nature, such as generated data or per-theme stylesheets; the largest matching limit wins) and `dup_exclude` (a list of globs, default `[]`: source files kept as copies on
purpose, left out of the duplicate count and its examples only, every other signal still reads them). A duplicated
block is a run of `dup_window` consecutive meaningful lines found in more than one place, counted once per copy;
a one-line import statement is not a meaningful line. **Amber**: something to clean up. **Red**: clean up the code before adding features.

## Direction

The code is the truth (vibe-flow). An audit brings the documents in line with what is built; it never
treats the specification as the authority over the code it was derived from.

## The auditors

| Agent | Fixes directly | Files |
|---|---|---|
| definition-auditor | duplicates merged, vague criteria made measurable from what is built, missing `requires`, wording | product-intent questions only |
| design-auditor | stubs filled from the built app, missing screens and flows, mockups, callouts, coverage gaps, relations | product-intent questions only |
| specification-auditor | clauses and prose corrected to the code, missing test cases, cycles, A-/M- gaps, suspects settled | a `bug` issue only where the code contradicts a prompt |
| code-auditor | nothing | refactor issues |
| site-auditor | stale or missing module pages, broken citations, the build-and-run page | — |

Auditors correct documents with `editorial` or `clarification` records (`correction` when the meaning
was wrong), one record per item per audit, released as a `patch` (versioning). They never change what the product does: that takes a prompt.

## Settling suspects

Once per audit, each auditor reads its tier's suspect citations (`vio-docs suspects --tier <tier>`): a
citer that still holds is left as it is, one that does not is corrected. Then, after the tier's release,
`vio-docs repin --all --tier <tier>` re-baselines every citer at once. A repin writes no change record, so
nothing downstream becomes suspect: the audit ends with none, in one release, with no cascade.
`constrains` and `constrained_by` are one link; only the constrained item can be suspect.

## Questions

Auditors decide wording, measurable bars and structure themselves, from the code, its tests, its
configuration and `shared/` packs. They ask the developer only about product intent the code cannot show
(what a person should be able to do, what matters more), at most three per audit, each with options and
a recommendation. The orchestrator answers whatever the code or the documents settle, and passes on only
the rest.

## The completeness test (design)

For each feature with a UI, a use case that serves it; for each use case, a persona, a flow and its
screens; for each screen the app shows, a screen item with elements, states and a mockup or its exemption; for each
screen, a use case that reaches it; error states and empty states designed. Each gap becomes an item or a
recorded gap. `vio-docs coverage --tier design` lists what a tool can see, and `vio-docs mockups` names the
mockup or exemption of every screen (`drawn`, `exempt`, `missing`; `counts`, and the tier's `pack`).

**Backfilling mockups** (design-auditor; documents only, as drafts and records). A screen is in scope when
its state is `missing`, or `exempt` with a reason that says the mockup is to be backfilled (the migration
reason). For each, draw a `.mockitdown` file in its folder, in the tier's pack, from the screen's clauses
and the app, tagging every element `.id("E<n>")` for its clause `E<n>`; remove the `mockup:` line in the
same record (a drawn mockup wins, but the leftover exemption is warned about as stale). Where no picture
can help, write `mockup: none — <reason>` (`vio-docs mockups exempt <ID>… --reason "<text>" --issue <n>`
for several at once). In a tier whose screens already have mockups, also tag the `E` clauses `coverage`
reports as not tagged `.id("E<n>")`, and redraw one in another pack than the tier's. Never remove a mockup
without drawing its replacement. Draw as many as the run can check, most used screens first (`vio-docs
check` must pass); the rest stay `missing` or exempt for the next audit. Report how many were drawn,
exempted and tagged, and how many are left (`vio-docs mockups` counts).

## The completeness test (specification)

For each module, an A- element; for each stored entity, an M- item; for each external interface and
configuration value, a clause; for each user-visible behaviour, a requirement with a test case; error
handling, limits and platforms specified. Each gap becomes a clause or a recorded gap.

## Refactor issues

Type `feature`, label `refactor`, priority `high`, spec-refs to the A- items concerned. The body names
what changes, why, which files, and the tests that guard the behaviour. A refactor is done when the
floors hold and also: the tests are unchanged and pass, no feature or requirement changed, the A- items
and implementation pages are updated, and it was committed with `vio commit --refactor`.
