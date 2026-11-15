# The VibeItOut flow

A prototype runs **prompt → define → specify → queue → build → documents as built**. No step waits for
an approval. Clarification still exists, and automatic floors stand where the gates were.

## Where things are

- Code: `main`. Documents: the `docs` branch, checked out as the worktree named in `.specitout/sdd.json`
  (`docs.worktree`, also in `sio env`): `definition/`, `specification/`, `implementation/` (narrative pages
  under `narrative/`, the ledger under `ledger/`) and one `site.yml` for all three.
- Documents are never written under `main`, and code never in the docs worktree; the VibeItOut hook refuses both.

## A prompt (vibe-change)

1. Classify it: new feature, change, bug, refactor or question. A question is answered in conversation.
   An ambiguous intent is asked about now — conversation is the cheapest clarification.
2. Define before you specify, and specify before you file issues, even for a one-line change.
3. A bug names the requirement it violates; when none does, the specification was incomplete and the fix adds one.
4. A refactor changes no feature or requirement, only A- items and implementation pages.
5. An issue body quotes the prompt verbatim, so the trace reaches the developer's words.
6. The chat session never writes code: every code change is a queued issue.
7. Releases: `minor` per prompt on each tier it changed, `patch` per completed issue.
8. Feedback is the next prompt. It changes items through change records; nothing is reopened.

## An issue (prototype-implementer)

1. Context: `sio context <id>`, then the vault for the area.
2. Tests first, from the cited test cases (TC-n), failing.
3. Code until they pass.
4. As built: where the code differs from a clause, draft the item, correct it and record it
   (`--kind revision|correction --summary "as built: …"`). An item written after its code carries
   `reverse_engineered: true`.
5. Discovered behaviour (an error case, a default, a limit) becomes clauses or a requirement citing its feature.
6. Implementation site: update the pages of the modules touched (add new pages to `site.yml`), then
   `sio-docs ledger record <R-ID> --summary … --pages … --issue <id>` per requirement implemented.
7. `sio-docs release --bump patch` per tier changed; `sio commit <id> --summary …`.
8. The floors, then `sio issues finish <id> --run <run> --result done` and
   `sio issues close <id> --reason completed --run <run>`. A failed floor: comment the reason, finish `failed`.

## The floors

Nobody approves, so an issue is done only when all of these hold:
- the project's tests pass (`implementation.test` in the manifest), including the issue's test cases;
- `sio-docs check` passes on all three tiers, and no requirement the issue cites is drafted or suspect;
- `sio commit` made the linked commits;
- a bug cites the requirement it violated, or the one it added.

## sio commit

`sio commit <issue> --summary S` builds and checks the docs worktree, commits it first, then commits the
code with the trailers `Issue: #n`, `Docs: <docs sha>` and `Spec-Ref:` (the issue's references, plus any
`--spec-ref`). It refuses a failing check, and changed code with no changed document unless
`--no-doc-change "<reason>"` — for changes no document describes (a typo, a build file). `--refactor`
marks a refactor. One lock covers both worktrees' indexes.

## Clarification

When neither the documents nor the vault settle a decision, never guess. Comment the question with its
options, label the issue `needs-clarification`, finish the entry `failed` (reason: clarification), and
move on. Its dependents wait as `blocked`; `vibe-answer` re-queues it.

## Labels in a prototype

An agent-filed issue opens at `under-review`; set it `ready` at once — there is no gate. `approved`,
`in-review`, `implemented` and `verified` are not used: done is a finished entry, a closed issue and
its trailers in git. A refactor is a `feature` issue with the `refactor` label.
