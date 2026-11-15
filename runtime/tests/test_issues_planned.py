"""Spec 1.33.0 — planned queue entries (R-ISSUE-030; SpecItOut#88).

Work can be added to the queue without starting it, and started later as one ordered pass.
A planned entry has no run, so nothing about it can be misread as alive, dead or orphaned;
it locks nothing; and starting it re-checks the gate it would have met when it was added.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_queue import QueueBase  # noqa: E402

from specitout.issues import api  # noqa: E402
from specitout.issues import workqueue as wq  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


class PlannedBase(QueueBase):
    def plan(self, ids, action="implement"):
        return api.enqueue(self.ctx, project=self.P, ids=ids, action=action, actor="human:brian",
                           plan=True)

    def dispatch(self, ids=None, runs=None):
        return api.dispatch(self.ctx, project=self.P, ids=ids, runs=runs, actor="human:brian")


class TestAddToQueue(PlannedBase):
    def test_add_to_queue_appends_a_planned_entry_with_no_run(self):
        n = self.ready()
        out = self.plan([n])
        self.assertIsNone(out["run"])
        [entry] = self.entries()
        self.assertEqual((entry["issue"], entry["action"], entry["state"]), (n, "implement", "planned"))
        self.assertIsNone(entry["run"])
        self.assertEqual(entry["queued_by"], "human:brian")
        self.assertTrue(entry["queued"])
        self.assertFalse(entry["active"])
        self.assertTrue(entry["planned"])

    def test_the_stored_entry_has_an_empty_run(self):
        self.plan([self.ready()])
        text = self.queue_file().read_text()
        self.assertIn("    state: planned", text)
        self.assertRegex(text, r"\n    run: *\n")

    def test_plan_takes_no_run(self):
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[self.ready()], action="implement",
                        actor="human:brian", plan=True, run=wq.new_run_id(api.now()))
        self.assertIn("no run", str(err.exception))

    def test_the_gate_still_applies_when_planning(self):
        n = self.feature()["created"]["id"]      # at triage: Implement is not valid
        with self.assertRaises(IssueError):
            self.plan([n])
        self.assertEqual(self.entries(), [])

    def test_planning_twice_is_refused_naming_the_planned_entry(self):
        n = self.ready()
        self.plan([n])
        with self.assertRaises(IssueError) as err:
            self.plan([n])
        self.assertIn("planned", str(err.exception))
        self.assertEqual(len(self.entries()), 1)


class TestPlannedLocksNothing(PlannedBase):
    def test_a_planned_issue_can_be_edited_and_relabelled_by_any_actor(self):
        n = self.ready()
        self.plan([n])
        api.edit(self.ctx, project=self.P, n=n, title="Renamed", actor="agent:claude")
        api.label(self.ctx, project=self.P, n=n, set_label="in-progress", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "in-progress")

    def test_a_planned_entry_is_never_stale_or_resumed(self):
        self.plan([self.ready()])
        listing = api.queue(self.ctx, project=self.P)
        self.assertEqual((listing["active"], listing["stale"]), (0, 0))
        self.assertIs(listing["entries"][0]["stale"], False)
        resumed = api.resume(self.ctx, project=self.P)
        self.assertIsNone(resumed["resume_at"])
        self.assertEqual(resumed["remaining"], [])

    def test_the_planned_filter_lists_planned_entries_and_active_does_not(self):
        self.plan([self.ready()])
        self.assertEqual(api.queue(self.ctx, project=self.P, state="planned")["count"], 1)
        self.assertEqual(api.queue(self.ctx, project=self.P, state="active")["count"], 0)

    def test_show_reports_the_planned_entry_as_the_issues_queue_state(self):
        n = self.ready()
        self.plan([n])
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["queue"]["state"], "planned")


class TestTriggeringAPlannedIssue(PlannedBase):
    def test_triggering_the_same_action_starts_the_planned_entry(self):
        n = self.ready()
        self.plan([n])
        run = wq.new_run_id(api.now())
        out = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement",
                          actor="human:brian", run=run)
        [entry] = self.entries()
        self.assertEqual((entry["state"], entry["run"], entry["seq"]), ("waiting", run, 1))
        self.assertEqual(out["entries"][0]["seq"], 1)

    def test_triggering_a_different_action_is_refused_naming_the_planned_entry(self):
        n = self.ready()
        self.plan([n])
        with self.assertRaises(IssueError) as err:
            api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian")
        self.assertIn("planned", str(err.exception))
        self.assertIn("implement", str(err.exception))
        self.assertEqual([e["state"] for e in self.entries()], ["planned"])


class TestDispatch(PlannedBase):
    def test_start_queue_orders_by_addition_adjusted_for_depends_on(self):
        a, b, c = self.ready("A"), self.ready("B"), self.ready("C")
        api.edit(self.ctx, project=self.P, n=a, depends_on=[c], actor="human:brian")
        self.plan([a])
        self.plan([b])
        self.plan([c])
        out = self.dispatch()
        self.assertEqual(len(out["runs"]), 1)
        self.assertEqual(out["runs"][0]["role"], "implementer")
        self.assertEqual(out["runs"][0]["order"], [b, c, a])
        self.assertEqual([s["issue"] for s in out["started"]], [b, c, a])
        self.assertEqual(out["skipped"], [])
        run = out["runs"][0]["run"]
        self.assertEqual({(e["state"], e["run"]) for e in self.entries()}, {("waiting", run)})

    def test_one_run_per_role(self):
        r1, r2 = self.feature(title="R1")["created"]["id"], self.feature(title="R2")["created"]["id"]
        i = self.ready("I")
        self.plan([r1], action="review")
        self.plan([i])
        self.plan([r2], action="review")
        runs = [wq.new_run_id(api.now()), wq.new_run_id(api.now())]
        out = self.dispatch(runs=runs)
        by_role = {r["role"]: r for r in out["runs"]}
        self.assertEqual(set(by_role), {"reviewer", "implementer"})
        self.assertEqual(by_role["reviewer"]["order"], [r1, r2])
        self.assertEqual(by_role["implementer"]["order"], [i])
        self.assertEqual({r["run"] for r in out["runs"]}, set(runs))
        self.assertNotEqual(by_role["reviewer"]["run"], by_role["implementer"]["run"])

    def test_an_entry_that_fails_its_gate_and_its_dependents_stay_planned(self):
        a, b, c = self.ready("A"), self.ready("B"), self.ready("C")
        api.edit(self.ctx, project=self.P, n=c, depends_on=[a], actor="human:brian")
        self.plan([a, b, c])
        api.label(self.ctx, project=self.P, n=a, set_label="in-progress", actor="human:brian")
        out = self.dispatch()
        self.assertEqual([s["issue"] for s in out["started"]], [b])
        skipped = {s["issue"]: s["reason"] for s in out["skipped"]}
        self.assertEqual(set(skipped), {a, c})
        self.assertIn("in-progress", skipped[a])
        self.assertIn(f"#{a}", skipped[c])
        states = {e["issue"]: e["state"] for e in self.entries()}
        self.assertEqual(states, {a: "planned", b: "waiting", c: "planned"})

    def test_dispatch_names_entries_and_refuses_an_issue_with_nothing_planned(self):
        a, b = self.ready("A"), self.ready("B")
        self.plan([a, b])
        out = self.dispatch(ids=[b])
        self.assertEqual([s["issue"] for s in out["started"]], [b])
        self.assertEqual({e["issue"]: e["state"] for e in self.entries()}, {a: "planned", b: "waiting"})
        with self.assertRaises(IssueError):
            self.dispatch(ids=[b])

    def test_dispatch_with_nothing_planned_starts_nothing(self):
        out = self.dispatch()
        self.assertEqual((out["started"], out["skipped"], out["runs"]), ([], [], []))

    def test_a_started_entry_locks_its_issue_against_other_runs(self):
        n = self.ready()
        self.plan([n])
        run = self.dispatch()["runs"][0]["run"]
        with self.assertRaises(IssueError):
            api.label(self.ctx, project=self.P, n=n, set_label="in-review", actor="agent:claude")
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")

    def test_more_runs_than_roles_need_is_fine_and_too_few_is_refused(self):
        r = self.feature(title="R")["created"]["id"]
        i = self.ready("I")
        self.plan([r], action="review")
        self.plan([i])
        with self.assertRaises(IssueError):
            self.dispatch(runs=[wq.new_run_id(api.now())])
        self.assertEqual({e["state"] for e in self.entries()}, {"planned"})


class TestRemove(PlannedBase):
    def test_removing_a_planned_entry_cancels_it_without_a_comment(self):
        n = self.ready()
        self.plan([n])
        out = api.cancel(self.ctx, project=self.P, n=n, actor="human:brian")
        self.assertEqual(out["count"], 1)
        self.assertEqual([e["state"] for e in self.entries()], ["cancelled"])
        self.assertEqual(api.comments(self.ctx, project=self.P, n=n)["comments"], [])
        self.plan([n])    # history never blocks a new entry

    def test_the_planned_entry_survives_a_new_context(self):
        n = self.ready()
        self.plan([n])
        self.ctx.close()
        self.ctx = self.new_ctx()
        self.assertEqual([e["state"] for e in self.entries()], ["planned"])
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["queue"]["state"], "planned")


class TestCli(PlannedBase):
    def test_enqueue_plan_and_dispatch_on_the_command_line(self):
        import json
        import subprocess
        import os
        n = self.ready()
        env = {**os.environ, "SPECITOUT_ACTOR": "human:brian"}
        env.pop("SPECITOUT_RUN", None)
        sio = [sys.executable, "-m", "specitout.sio", "issues"]
        cwd = str(Path(__file__).resolve().parents[1])
        out = subprocess.run(sio + ["enqueue", str(n), "--action", "implement", "--plan",
                                    "--project", self.P], capture_output=True, text=True, env=env, cwd=cwd)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout)["entries"][0]["state"], "planned")
        run = wq.new_run_id(api.now())
        out = subprocess.run(sio + ["dispatch", "--run", run, "--project", self.P],
                             capture_output=True, text=True, env=env, cwd=cwd)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout)["runs"][0]["run"], run)


if __name__ == "__main__":
    unittest.main()
