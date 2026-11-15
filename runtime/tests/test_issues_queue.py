"""Spec 1.10.0 — the project's work queue (R-ISSUE-015..018).

The behaviours these cover are the ones that are expensive to get wrong: a batch that
claims some issues and not others, a second run taking an issue that is already held, an
issue that moves under a running agent, and a crashed run that locks its issues forever.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_local import LocalBase, git  # noqa: E402

from specitout.issues import api  # noqa: E402
from specitout.issues import workqueue as wq  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


def dead_pid() -> int:
    """A pid that has certainly exited: started here, waited for, and reaped."""
    proc = subprocess.Popen([sys.executable, "-c", ""])
    proc.wait()
    return proc.pid


class QueueBase(LocalBase):
    def ready(self, title="Add re-run", **kw):
        """An open issue at `ready` — the lifecycle `implement` can be triggered from."""
        out = self.feature(title=title, **kw)
        n = out["created"]["id"]
        api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="agent:claude")
        return n

    def queue_file(self) -> Path:
        return self.ctx.store(self.ctx.project(self.P)).queue_path

    def entries(self):
        return api.queue(self.ctx, project=self.P)["entries"]


class TestFormat(QueueBase):
    def test_queue_file_matches_the_format_page(self):
        n = self.ready()
        out = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        text = self.queue_file().read_text()
        self.assertTrue(text.startswith("---\nversion: 1\nentries:\n"), text)
        for line in ("  - seq: 1", "    issue: 1", "    action: implement", "    state: waiting",
                     f"    run: {out['run']}", "    queued-by: human:brian", "    finished:"):
            self.assertIn(line, text)
        self.assertIn("Written only by the issue client. See R-ISSUE-015.", text)

    def test_unknown_keys_survive_a_write(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        path = self.queue_file()
        path.write_text(path.read_text().replace("entries:", "dispatcher: swift-app\nentries:", 1)
                        .replace("    finished:", "    finished:\n    note: by hand", 1))
        n2 = self.ready("Second")
        api.enqueue(self.ctx, project=self.P, ids=[n2], action="implement", actor="human:brian")
        text = path.read_text()
        self.assertIn("dispatcher: swift-app", text)
        self.assertIn("note: by hand", text)

    def test_every_change_is_committed_on_the_issues_branch(self):
        n = self.ready()
        before = self.branch_commits()
        out = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.assertEqual(self.branch_commits(), before + 1)
        self.assertTrue(out["commit"])
        self.assertIn("queue.md", git(self.proj, "show", "--name-only", "--format=", "issues"))

    def test_the_queue_is_not_stored_in_the_index_and_survives_a_rebuild(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        api.sync(self.ctx, project=self.P, reindex_only=True)
        self.assertEqual(len(self.entries()), 1)


class TestEnqueue(QueueBase):
    def test_batch_shares_one_run_and_keeps_the_given_order(self):
        ids = [self.ready("A"), self.ready("B"), self.ready("C")]
        out = api.enqueue(self.ctx, project=self.P, ids=ids, action="implement", actor="human:brian")
        self.assertEqual(out["count"], 3)
        self.assertEqual({e["run"] for e in out["entries"]}, {out["run"]})
        self.assertEqual([e["issue"] for e in out["entries"]], ids)
        self.assertEqual([e["seq"] for e in out["entries"]], [1, 2, 3])
        self.assertEqual([e["state"] for e in out["entries"]], ["waiting"] * 3)

    def test_a_blocked_member_queues_none_of_the_batch(self):
        a, b, c = self.ready("A"), self.ready("B"), self.ready("C")
        api.enqueue(self.ctx, project=self.P, ids=[b], action="implement", actor="human:brian")
        api.queue_start(self.ctx, project=self.P, n=b, run=self.entries()[0]["run"], actor="human:brian")
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[a, b, c], action="implement", actor="human:brian")
        self.assertIn("no issue in this batch was queued", str(err.exception))
        self.assertIn("in-progress", str(err.exception))
        # Atomic: only the pre-existing entry is there, and a and c are still free.
        self.assertEqual([e["issue"] for e in self.entries()], [b])
        api.enqueue(self.ctx, project=self.P, ids=[a, c], action="implement", actor="human:brian")

    def test_a_second_enqueue_is_refused_and_names_the_holding_run(self):
        n = self.ready()
        out = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="agent:claude")
        self.assertIn(out["run"], str(err.exception))
        self.assertIn("human:brian", str(err.exception))

    def test_the_same_issue_twice_in_one_batch_is_refused(self):
        n = self.ready()
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[n, n], action="implement", actor="human:brian")
        self.assertIn("twice", str(err.exception))
        self.assertEqual(self.entries(), [])

    def test_an_action_the_lifecycle_cannot_take_is_refused(self):
        n = self.feature()["created"]["id"]          # under-review, not ready
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.assertIn("'ready'", str(err.exception))
        # review is ungated, so the same issue can still be reviewed
        api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian")

    def test_a_diagnosed_bug_can_be_queued_for_implementation_without_relabelling(self):
        # R-ISSUE-016 (1.12.0): implement requires `ready`, or `diagnosed` for a bug, whose
        # flow reaches implementation without passing through `ready`.
        n = api.create(self.ctx, project=self.P, title="Crash on save", issue_type="bug",
                       actor="human:brian")["created"]["id"]
        api.edit(self.ctx, project=self.P, n=n, spec_refs=["app/x.md#r-x-001"], actor="agent:claude")
        api.comment(self.ctx, project=self.P, n=n, body="Cause, spec pages, fix.", actor="agent:claude")
        api.label(self.ctx, project=self.P, n=n, set_label="diagnosed", actor="agent:claude")
        out = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.assertEqual(out["entries"][0]["issue"], n)

    def test_a_bug_at_triage_cannot_be_queued_for_implementation(self):
        n = api.create(self.ctx, project=self.P, title="Crash on save", issue_type="bug",
                       actor="human:brian")["created"]["id"]
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.assertIn("'diagnosed'", str(err.exception))

    def test_a_closed_issue_cannot_be_queued(self):
        n = self.ready()
        api.close(self.ctx, project=self.P, n=n, reason="completed", actor="human:brian")
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian")
        self.assertIn("closed", str(err.exception))

    def test_unknown_issue_and_unknown_action_are_refused(self):
        with self.assertRaises(IssueError):
            api.enqueue(self.ctx, project=self.P, ids=[99], action="review", actor="human:brian")
        with self.assertRaises(IssueError):
            api.enqueue(self.ctx, project=self.P, ids=[self.ready()], action="deploy", actor="human:brian")


class TestHistory(QueueBase):
    def test_a_finished_entry_is_kept_and_does_not_block_re_queueing(self):
        n = self.ready()
        first = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement",
                            actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=n, run=first, actor="agent:claude")
        api.queue_finish(self.ctx, project=self.P, n=n, run=first, result="done", actor="agent:claude")
        second = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement",
                             actor="human:brian")["run"]
        entries = self.entries()
        self.assertEqual([e["state"] for e in entries], ["done", "waiting"])
        self.assertEqual([e["seq"] for e in entries], [1, 2])          # never reused
        self.assertNotEqual(first, second)
        self.assertIsNotNone(entries[0]["finished"])

    def test_a_cancelled_entry_does_not_block_re_queueing(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        api.cancel(self.ctx, project=self.P, n=n, actor="human:brian")
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.assertEqual([e["state"] for e in self.entries()], ["cancelled", "waiting"])

    def test_finish_needs_the_owning_run_and_an_in_progress_entry(self):
        n = self.ready()
        run = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement",
                          actor="human:brian")["run"]
        with self.assertRaises(IssueError) as err:
            api.queue_finish(self.ctx, project=self.P, n=n, run=run, result="done", actor="agent:claude")
        self.assertIn("waiting", str(err.exception))
        with self.assertRaises(IssueError) as err:
            api.queue_start(self.ctx, project=self.P, n=n, run="someone-else", actor="agent:claude")
        self.assertIn("holds no queue entry", str(err.exception))


class TestMutationLock(QueueBase):
    """R-ISSUE-017: locked against mutation, never against comments."""

    def setUp(self):
        super().setUp()
        self.n = self.ready()
        self.run = api.enqueue(self.ctx, project=self.P, ids=[self.n], action="implement",
                               actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=self.n, run=self.run, actor="agent:claude")

    def test_edit_label_close_and_reopen_are_refused_and_name_the_run(self):
        calls = [
            lambda: api.edit(self.ctx, project=self.P, n=self.n, title="New", actor="human:brian"),
            lambda: api.label(self.ctx, project=self.P, n=self.n, set_label="in-review",
                              actor="human:brian"),
            lambda: api.close(self.ctx, project=self.P, n=self.n, reason="completed",
                              actor="human:brian"),
            lambda: api.reopen(self.ctx, project=self.P, n=self.n, actor="human:brian"),
        ]
        for call in calls:
            with self.assertRaises(IssueError) as err:
                call()
            self.assertIn(self.run, str(err.exception))
            self.assertIn("in-progress", str(err.exception))

    def test_a_comment_is_always_allowed(self):
        out = api.comment(self.ctx, project=self.P, n=self.n, body="Redirect: skip the cache",
                          actor="human:brian")
        self.assertEqual(out["comment"], 1)

    def test_the_holding_run_is_not_locked_out_of_its_own_issue(self):
        api.label(self.ctx, project=self.P, n=self.n, set_label="in-review", actor="agent:claude",
                  run=self.run)
        self.assertEqual(api.show(self.ctx, project=self.P, n=self.n)["lifecycle"], "in-review")

    def test_a_finished_entry_stops_locking_the_issue(self):
        api.queue_finish(self.ctx, project=self.P, n=self.n, run=self.run, result="done",
                         actor="agent:claude")
        api.label(self.ctx, project=self.P, n=self.n, set_label="in-review", actor="human:brian")

    def test_other_issues_are_untouched(self):
        other = self.ready("Other")
        api.label(self.ctx, project=self.P, n=other, set_label="in-review", actor="human:brian")

    def test_show_reports_the_queue_state_and_it_is_not_on_the_issue_file(self):
        out = api.show(self.ctx, project=self.P, n=self.n)
        self.assertEqual(out["queue"]["state"], "in-progress")
        self.assertEqual(out["queue"]["run"], self.run)
        self.assertNotIn("queue", (self.wt() / "issue-00001.md").read_text())


class TestCancel(QueueBase):
    def test_cancelling_a_run_frees_every_issue_and_comments_on_each(self):
        ids = [self.ready("A"), self.ready("B")]
        run = api.enqueue(self.ctx, project=self.P, ids=ids, action="implement",
                          actor="human:brian")["run"]
        out = api.cancel(self.ctx, project=self.P, run=run, actor="human:brian",
                         reason="Wrong branch")
        self.assertEqual(out["count"], 2)
        self.assertEqual([e["state"] for e in self.entries()], ["cancelled", "cancelled"])
        for n in ids:
            thread = api.comments(self.ctx, project=self.P, n=n)["comments"]
            self.assertEqual(len(thread), 1)
            self.assertIn(run, thread[0]["body"])
            self.assertIn("cancelled", thread[0]["body"])
            self.assertIn("Wrong branch", thread[0]["body"])
            api.label(self.ctx, project=self.P, n=n, set_label="in-review", actor="human:brian")

    def test_cancelling_one_issue_leaves_the_runs_other_entries_alone(self):
        a, b = self.ready("A"), self.ready("B")
        api.enqueue(self.ctx, project=self.P, ids=[a, b], action="implement", actor="human:brian")
        api.cancel(self.ctx, project=self.P, n=a, actor="human:brian")
        self.assertEqual([(e["issue"], e["state"]) for e in self.entries()],
                         [(a, "cancelled"), (b, "waiting")])

    def test_cancel_needs_exactly_one_target_and_an_active_entry(self):
        n = self.ready()
        with self.assertRaises(IssueError):
            api.cancel(self.ctx, project=self.P, actor="human:brian")
        with self.assertRaises(IssueError):
            api.cancel(self.ctx, project=self.P, n=n, run="r", actor="human:brian")
        with self.assertRaises(IssueError) as err:
            api.cancel(self.ctx, project=self.P, n=n, actor="human:brian")
        self.assertIn("nothing to cancel", str(err.exception))


class TestCancelOnASpecificationProject(QueueBase):
    """R-ISSUE-017 (1.11.0): the cancellation comment MUST NOT move the lifecycle label, so
    a developer cancelling on a specification issue does not mark it feedback-provided."""
    KIND = "specification"

    def test_a_human_cancellation_comment_leaves_the_label_alone(self):
        n = api.create(self.ctx, project=self.P, title="Specify re-run", issue_type="requirement",
                       actor="human:brian")["created"]["id"]
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "triage")
        api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian")
        out = api.cancel(self.ctx, project=self.P, n=n, actor="human:brian", reason="Not now")
        self.assertEqual(len(out["comments"]), 1)
        self.assertNotIn("lifecycle_changed", str(out))
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "triage")

    def test_an_ordinary_human_comment_still_sets_feedback_provided(self):
        n = api.create(self.ctx, project=self.P, title="Specify re-run", issue_type="requirement",
                       actor="human:brian")["created"]["id"]
        api.comment(self.ctx, project=self.P, n=n, body="Please also cover X", actor="human:brian")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "feedback-provided")


class TestResumeAndStaleness(QueueBase):
    def test_resume_continues_from_the_first_unfinished_entry(self):
        ids = [self.ready("A"), self.ready("B"), self.ready("C")]
        run = api.enqueue(self.ctx, project=self.P, ids=ids, action="implement",
                          actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=ids[0], run=run, actor="agent:claude")
        api.queue_finish(self.ctx, project=self.P, n=ids[0], run=run, result="done", actor="agent:claude")
        api.queue_start(self.ctx, project=self.P, n=ids[1], run=run, actor="agent:claude")
        out = api.resume(self.ctx, project=self.P)
        self.assertEqual(out["resume_at"]["issue"], ids[1])          # not the first entry
        self.assertEqual(out["resume_at"]["state"], "in-progress")
        self.assertEqual([e["issue"] for e in out["remaining"]], ids[1:])

    def test_resume_on_a_finished_queue_has_nothing_to_resume(self):
        n = self.ready()
        run = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement",
                          actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        api.queue_finish(self.ctx, project=self.P, n=n, run=run, result="failed", actor="agent:claude")
        out = api.resume(self.ctx, project=self.P)
        self.assertIsNone(out["resume_at"])
        self.assertEqual(out["remaining"], [])

    def test_a_dead_runs_entry_is_stale_and_a_live_ones_is_not(self):
        live, dead = self.ready("A"), self.ready("B")
        api.enqueue(self.ctx, project=self.P, ids=[live], action="implement", actor="human:brian",
                    run=wq.new_run_id(api.now()))          # owned by this (live) process
        api.enqueue(self.ctx, project=self.P, ids=[dead], action="implement", actor="human:brian",
                    run=wq.new_run_id(api.now(), pid=dead_pid()))
        by_issue = {e["issue"]: e for e in self.entries()}
        self.assertFalse(by_issue[live]["stale"])
        self.assertTrue(by_issue[dead]["stale"])
        self.assertEqual([e["issue"] for e in api.resume(self.ctx, project=self.P)["stale"]], [dead])

    def test_staleness_is_derived_and_never_written(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian",
                    run=wq.new_run_id(api.now(), pid=dead_pid()))
        before = self.branch_commits()
        self.assertTrue(self.entries()[0]["stale"])
        self.assertEqual(self.branch_commits(), before)
        self.assertNotIn("stale", self.queue_file().read_text())

    def test_a_run_id_that_carries_no_pid_reports_unknown_liveness(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian",
                    run="2026-09-22T17:04:11Z-4f2a1c")
        self.assertIsNone(self.entries()[0]["stale"])

    def test_a_one_shot_enqueue_names_no_owner_so_its_liveness_is_unknown(self):
        # R-ISSUE-018 (1.12.0): a run started by a process that exits immediately MUST name
        # no owner — its entries must not read as stale while a session is working them.
        n = self.ready()
        run = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement",
                          actor="human:brian")["run"]
        self.assertIsNone(wq.run_pid(run))
        self.assertIsNone(self.entries()[0]["stale"])
        self.assertEqual(api.resume(self.ctx, project=self.P)["stale"], [])

    def test_the_cli_enqueue_also_mints_an_ownerless_run(self):
        n = self.ready()
        env = {**os.environ, "SPECITOUT_ACTOR": "human:brian",
               "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
        env.pop("SPECITOUT_RUN", None)
        proc = subprocess.run([sys.executable, "-m", "specitout.sio", "issues", "enqueue", str(n),
                               "--action", "implement"],
                              capture_output=True, text=True, env=env, cwd=self.proj)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIsNone(self.entries()[0]["stale"])

    def test_an_implement_entry_finished_at_the_gate_lets_the_human_approve(self):
        # R-ISSUE-018: implement finishes when the work reaches the approval gate, not at
        # close; an entry still held there would make the client refuse the human's approved.
        n = self.ready()
        run = wq.new_run_id(api.now())
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian", run=run)
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        api.label(self.ctx, project=self.P, n=n, set_label="in-progress", actor="agent:claude", run=run)
        # 1.24.0: `in-review` is implement's outcome, so setting it finishes the entry in the
        # same write and the human's approval is not refused; an explicit finish is a no-op.
        api.label(self.ctx, project=self.P, n=n, set_label="in-review", actor="agent:claude", run=run)
        api.label(self.ctx, project=self.P, n=n, set_label="approved", actor="human:brian")
        again = api.queue_finish(self.ctx, project=self.P, n=n, run=run, result="done", actor="agent:claude")
        self.assertTrue(again["already"])
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "approved")

    def test_only_an_active_entry_can_be_stale(self):
        n = self.ready()
        run = wq.new_run_id(api.now(), pid=dead_pid())
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian", run=run)
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        api.queue_finish(self.ctx, project=self.P, n=n, run=run, result="failed", actor="agent:claude")
        self.assertFalse(self.entries()[0]["stale"])

    def test_cancelling_a_stale_entry_frees_the_issue_for_a_new_trigger(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian",
                    run=wq.new_run_id(api.now(), pid=dead_pid()))
        api.cancel(self.ctx, project=self.P, n=n, actor="human:brian")
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.assertEqual(self.entries()[-1]["state"], "waiting")


class TestQueueListing(QueueBase):
    def test_the_state_filter_and_active(self):
        a, b = self.ready("A"), self.ready("B")
        run = api.enqueue(self.ctx, project=self.P, ids=[a, b], action="implement",
                          actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=a, run=run, actor="agent:claude")
        api.queue_finish(self.ctx, project=self.P, n=a, run=run, result="done", actor="agent:claude")
        self.assertEqual(api.queue(self.ctx, project=self.P)["count"], 2)
        self.assertEqual(api.queue(self.ctx, project=self.P, state="done")["count"], 1)
        self.assertEqual(api.queue(self.ctx, project=self.P, state="active")["count"], 1)
        self.assertEqual(api.queue(self.ctx, project=self.P, state="active")["entries"][0]["issue"], b)
        with self.assertRaises(IssueError):
            api.queue(self.ctx, project=self.P, state="nonsense")

    def test_a_project_that_never_queued_anything_has_an_empty_queue(self):
        out = api.queue(self.ctx, project=self.P)
        self.assertEqual(out["count"], 0)
        self.assertFalse(self.queue_file().exists())
        self.assertIsNone(api.resume(self.ctx, project=self.P)["resume_at"])

    def test_the_queue_survives_a_new_client_process(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")
        self.ctx.close()
        self.ctx = self.new_ctx()
        self.assertEqual([(e["issue"], e["state"]) for e in self.entries()], [(n, "waiting")])


class TestRunIds(unittest.TestCase):
    def test_a_run_id_round_trips_its_pid(self):
        run = wq.new_run_id("2026-09-22T17:04:11Z", pid=4321)
        self.assertTrue(run.startswith("2026-09-22T17:04:11Z-"))
        self.assertEqual(wq.run_pid(run), 4321)
        self.assertTrue(wq.run_is_alive(wq.new_run_id("2026-09-22T17:04:11Z", pid=os.getpid())))

    def test_two_run_ids_from_one_process_in_one_second_differ(self):
        ids = {wq.new_run_id("2026-09-22T17:04:11Z") for _ in range(200)}
        self.assertGreater(len(ids), 190)

    def test_an_id_without_a_pid_says_nothing_about_liveness(self):
        self.assertIsNone(wq.run_pid("2026-09-22T17:04:11Z-4f2a1c"))
        self.assertIsNone(wq.run_is_alive("2026-09-22T17:04:11Z-4f2a1c"))


class TestOutcomeFinishesTheEntry(QueueBase):
    """R-ISSUE-018 (1.24.0): an action completes when the run holding it records the action's
    outcome. Before this, a session could set its outcome label and stop, and the queue still
    said the work was held (SpecItOut#64)."""

    def setUp(self):
        super().setUp()
        self.n = self.ready()
        self.run = api.enqueue(self.ctx, project=self.P, ids=[self.n], action="implement",
                               actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=self.n, run=self.run, actor="agent:claude")

    def entry(self):
        return [e for e in self.entries() if e["issue"] == self.n][-1]

    def test_a_label_that_is_not_an_outcome_leaves_the_entry_held(self):
        api.label(self.ctx, project=self.P, n=self.n, set_label="in-progress", actor="agent:claude",
                  run=self.run)
        self.assertEqual(self.entry()["state"], "in-progress")

    def test_setting_the_outcome_label_finishes_the_entry_in_the_same_write(self):
        api.label(self.ctx, project=self.P, n=self.n, set_label="in-progress", actor="agent:claude",
                  run=self.run)
        out = api.label(self.ctx, project=self.P, n=self.n, set_label="in-review", actor="agent:claude",
                        run=self.run)
        self.assertEqual(out["queue_finished"]["state"], "done")
        self.assertEqual(self.entry()["state"], "done")
        self.assertEqual(api.show(self.ctx, project=self.P, n=self.n)["lifecycle"], "in-review")
        # The issue is free: the developer's own decision is not refused by the queue lock.
        api.label(self.ctx, project=self.P, n=self.n, set_label="approved", actor="human:brian")

    def test_finish_with_outcome_sets_the_label_and_finishes(self):
        api.label(self.ctx, project=self.P, n=self.n, set_label="in-progress", actor="agent:claude",
                  run=self.run)
        out = api.queue_finish(self.ctx, project=self.P, n=self.n, run=self.run, result="done",
                               outcome="in-review", actor="agent:claude")
        self.assertEqual(out["state"], "done")
        self.assertEqual(out["outcome"], "in-review")
        self.assertEqual(api.show(self.ctx, project=self.P, n=self.n)["lifecycle"], "in-review")

    def test_an_outcome_of_another_action_is_refused_and_changes_nothing(self):
        with self.assertRaises(IssueError) as err:
            api.queue_finish(self.ctx, project=self.P, n=self.n, run=self.run, result="done",
                             outcome="applied", actor="agent:claude")
        self.assertIn("not an outcome of implement", str(err.exception))
        self.assertEqual(self.entry()["state"], "in-progress")
        self.assertEqual(api.show(self.ctx, project=self.P, n=self.n)["lifecycle"], "ready")

    def test_finishing_twice_is_a_no_op(self):
        api.queue_finish(self.ctx, project=self.P, n=self.n, run=self.run, result="done",
                         actor="agent:claude")
        again = api.queue_finish(self.ctx, project=self.P, n=self.n, run=self.run, result="done",
                                 actor="agent:claude")
        self.assertTrue(again["already"])
        self.assertEqual(again["state"], "done")

    def test_the_outcome_map_matches_the_requirement(self):
        self.assertEqual(wq.ACTION_OUTCOMES["review"],
                         ("under-review", "ready", "needs-clarification", "diagnosed", "spec-gap"))
        self.assertEqual(wq.ACTION_OUTCOMES["implement"], ("implemented", "in-review"))
        self.assertEqual(wq.ACTION_OUTCOMES["apply"], ("applied",))


class TestTheDatabaseIsWhatTheAppWatches(QueueBase):
    """R-ISSUE-023: the app learns of every change by watching the issue database, so every
    client write must update it — including a queue write, whose data lives on the branch —
    and a read must not, or the app would refresh in answer to its own reads."""

    def db_file(self) -> Path:
        return Path(self.ctx.conn.execute("PRAGMA database_list").fetchone()["file"])

    def queue_changed(self):
        key = self.ctx.project(self.P).key
        return self.ctx.conn.execute("SELECT queue_changed FROM projects WHERE key=?", (key,)).fetchone()[0]

    def test_a_queue_write_updates_the_database(self):
        n = self.ready()
        before = self.db_file().stat().st_mtime_ns
        api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian")
        self.assertIsNotNone(self.queue_changed())
        self.assertGreater(self.db_file().stat().st_mtime_ns, before)

    def test_reads_leave_the_database_untouched(self):
        n = self.ready()
        api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian")
        before = self.db_file().stat().st_mtime_ns
        api.list_issues(self.ctx, project=self.P)
        api.show(self.ctx, project=self.P, n=n, full=True)
        api.queue(self.ctx, project=self.P)
        api.labels(self.ctx, project=self.P)
        self.assertEqual(self.db_file().stat().st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
