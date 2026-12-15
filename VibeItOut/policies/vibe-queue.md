# The queue and run control

## Run control

`vio run play|pause|stop|status` keeps the run's state in `.specitout/run.json` (untracked):
**stopped** · **playing** · **pausing** (the current issue finishes, then the run stops) ·
**interrupted** (stopped while an issue was held). A frozen prototype never plays.

Issues are queued as planned entries (`vio issues enqueue … --action implement --plan`), so filing work
never starts it. `vio run play` and `vio run next` hand planned entries to the run; `vio run next`, asked
between issues and never in the middle of one, names the next issue or why there is none, and ends a
pausing or empty run.

## Order

- One issue at a time, in queue order; an issue starts only when every issue it depends on is done.
- A failed issue stays failed; the issues that depend on it wait (`vio run next` reports them blocked);
  independent issues continue.
- Refactor issues (priority high) go ahead of new features but never interrupt the current issue.
- While `code_status` (`vio health`) is red, `vio run next` passes over features not labelled `refactor` and
  returns the next bug or refactor; with only features ready it returns none, listed in `held_by_health`.
  Only the developer overrides, with `vio run play --allow-red` for that run: never pass it unasked. Only
  code signals turn it red; document signals and an audit due are amber and never hold the queue.

## One issue, one clean context

Each issue runs in a fresh session or a fresh `prototype-implementer` subagent, handed the issue number
and the run id from `vio run status`. Context never accumulates across a run, and a failure stays
contained to its issue.

## The implementer's model

Only when the session start lists no override for `prototype-implementer` does the issue choose: `sonnet`
for an issue labelled `refactor`; `opus` (the default) when the issue says it is complex, or an earlier attempt
of it failed for a reason other than a question. A listed override always wins.

## Recovery after an interruption

The next play reports `resume_first`. Then:
1. `vio issues resume --project .` names the held entry.
2. Inspect both worktrees (`git status` in each). Clean: restart the issue. Dirty: continue it, giving
   the implementer the diff of both worktrees as "work so far".
3. Never `git reset`. If the work cannot be continued, save it (`git stash push -u -m "wip/<id>"` in each
   worktree), name the stash in a comment, and restart the issue.

Issues, run state and documents live on disk or in git: closing the app, the terminal or the machine
loses nothing.

## Two sessions

The chat session (prompts) and the runner may work at the same time. The chat session edits only
documents and the queue, never code. A draft is a lock: an item with a `.draft/` belongs to the session
that drafted it, and no other session drafts it — a prompt that needs it waits for that issue, or files
its change as a follow-up issue depending on it. `vio commit` serializes commits; on "another session is
committing", retry.
