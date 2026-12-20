# The VibeItOut flow

A prototype runs **prompt → define → design → specify → queue → build → documents as built**. No step
waits for an approval. Design is skipped when the prototype has no design tier (no UI). Clarification still exists, and automatic floors stand where the gates were.

## Which way things flow

A prompt sets **intent**: vibe-change defines, designs and specifies it, and the queue builds it. Once
built, **the code is the truth**: the definition, design and specification describe it and are brought in
line with it — by the implementer as built, and in bulk at each audit. This is rapid prototyping with
periodic cleanup, not a specification the code must satisfy.

- No agent treats a clause as a gate on code it describes, except the `TC-n` tests the issue is building.
- Where code and a document disagree, correct the document, unless a prompt said otherwise; then the
  code is wrong, and that is a `bug` issue citing the prompt.
- Measurable criteria, wording and structure are taken from what is built (the code, its tests, `shared/`
  packs and config), never asked. The developer is asked only about product intent the code cannot show.
- Document bookkeeping (suspect citations, unstable items, untested requirements) is information. It
  never blocks an issue or the queue; the audit settles it (vibe-audit).
- An issue planned from documents (an `ING-n` stage, a test-case backfill) builds or verifies what is
  missing. Where existing code already does it differently, the code stands and the document is corrected.

## Where things are

- Code: `main`. Documents: the `docs` branch, checked out as the worktree named in `.specitout/sdd.json`
  (`docs.worktree`, also in `vio env`): `definition/`, `design/` when the product has a UI,
  `specification/`, `implementation/` (narrative pages under `narrative/`, the ledger under `ledger/`) and
  one `site.yml` for all of them.
- Documents are never written under `main`, and code never in the docs worktree; the VibeItOut hook refuses both.

## A prompt (vibe-change)

1. Classify it: new feature, change, bug, refactor or question. A question is answered in conversation.
   An ambiguous intent is asked about now — conversation is the cheapest clarification.
2. Define, then design, then specify, then file issues, even for a one-line change.
   - Define: features, acceptance criteria, `requires`.
   - Design: what the prompt changes about how a person uses the product — the use cases, flows and
     screens it touches, each citing the features it `serves` (policy design-format). Each screen or dialog
     the prompt adds or changes gets a mockup drawn in the tier's pack (`vio-docs mockups` names it) or the
     exemption `mockup: none — <reason>`. Once the tier names its pack, `vio issues` refuses `ready` and
     `enqueue --action implement` for an issue citing a screen with neither (details `mockups_missing`; with
     `design_gate: unavailable: <reason>` nothing is refused): draw or exempt the screens it names and
     retry; never file the issue at `triage` to get past it. A tier with many such screens is migrated, not
     fixed item by item (design-format). Nothing visible changes → no design change.
   - Specify: requirements citing their features and `design`, A-/M- items, and test cases: every
     requirement has `TC-n` files, and every `C` clause is verified by one of them (`verifies:`). A
     requirement without test cases is unfinished, not a style gap.
3. A bug names the requirement it violates; when none does, the specification was incomplete and the fix adds one.
4. A refactor changes no feature, design item or requirement, only A- items and implementation pages.
5. An issue body quotes the prompt verbatim, so the trace reaches the developer's words.
6. The chat session never writes code: every code change is a queued issue.
7. Releases: `minor` per prompt on each tier it changed, `patch` per completed issue.
8. A requirement implementing a design cites it (`design: [SCR-…, UXR-…]`); the issue's spec-refs
   include those design items, so the implementer reads them.
9. Feedback is the next prompt. It changes items through change records; nothing is reopened.

## An issue (prototype-implementer)

1. Context: `vio context <id>`, then the vault for the area.
2. Tests first, from the cited test cases (TC-n), failing.
3. Code until they pass.
4. As built: where the code differs from a clause, draft the item, correct it and record it, one record
   per item per issue (`--kind revision|correction --summary "as built (#n): …"`). Never add re-check
   notes, comments or records to the items that cite it: the suspects that follow are the audit's. An
   item written after its code carries `reverse_engineered: true`, and gets its `TC-n` files in the same
   issue, naming the tests that verify it.
5. Discovered behaviour (an error case, a default, a limit) becomes clauses or a requirement citing its feature.
   A built screen that differs from its design item is recorded the same way, as built: its elements,
   states and interactions corrected, and its mockup redrawn (mockitdown in the tier's pack, or a
   screenshot of the running build as `mockup.png` with callouts), unless the item already has a mockup that
   still matches. A screen the build adds that the design lacks gets a design item with a mockup the same
   way, or the exemption. Never remove a mockup without putting one in its place.
6. Implementation site: update the pages of the modules touched (add new pages to `site.yml`), then
   `vio-docs ledger record <R-ID> --summary … --pages … --issue <id>` per requirement implemented.
7. `vio-docs release --bump patch --tier <tier>` per tier changed (or `--pending` for each);
   `vio commit <id> --summary … --code <paths> --docs <item folders>`.
8. The floors, then `vio issues finish <id> --run <run> --result done` and
   `vio issues close <id> --reason completed --run <run>`. A failed floor: comment the reason, finish `failed`.

## The floors

Nobody approves, so an issue is done only when all of these hold:
- the project's tests pass (`implementation.test` in the manifest), including the issue's test cases;
- `vio-docs check` passes on every tier, and no item the issue cites is left drafted (suspect citations are
  information, never a floor);
- `vio commit` made the linked commits;
- a bug cites the requirement it violated, or the one it added.

## vio commit

`vio commit <issue> --summary S` builds and checks the docs worktree, commits it first, then commits the
code with the trailers `Issue: #n`, `Docs: <docs sha>` and `Spec-Ref:` (the issue's references, plus any
`--spec-ref`). It refuses a failing check, and changed code with no changed document unless
`--no-doc-change "<reason>"` — for changes no document describes (a typo, a build file). `--refactor`
marks a refactor. One lock covers both worktrees' indexes.

It commits only what it is told: `--code PATH` and `--docs PATH` (repeatable; files or folders, the
compiled site goes with the documents). With neither it takes every changed file of both worktrees; with
only one, it commits only that side and lists the other side's changes in `left_uncommitted` (`--code`
alone needs `--no-doc-change`, or `--docs` too). `.claude/`,
`.specitout/costs.jsonl` and `.specitout/run.json` are never committed, and files it left behind are
listed in `left_uncommitted`. When other sessions or auditors work at the same time, always name the paths.

## Clarification

When neither the documents nor the vault settle a decision, never guess. Comment the question with its
options, label the issue `needs-clarification`, finish the entry `failed` (reason: clarification), and
move on. Its dependents wait as `blocked`; `vibe-answer` re-queues it.

## Labels in a prototype

An agent files a complete issue (what to do, how to tell it is done, its spec refs) straight at `ready`
with `vio issues create … --label ready`; there is no gate. `approved`,
`in-review`, `implemented` and `verified` are not used: done is a finished entry, a closed issue and
its trailers in git. A refactor is a `feature` issue with the `refactor` label.
