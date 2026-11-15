"""Two-way forge sync (R-ISSUE-006, R-ISSUE-024, R-ISSUE-025), against the stub Gitea.

Every scenario here follows a Verification paragraph of those requirements. Nothing touches a
real forge: the forge is the in-memory stub of test_issues_forge, and the project is a
temporary repository.

Run: python3 -m unittest discover -s python/tests -t python/tests -p test_issues_sync.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from specitout.issues import api  # noqa: E402
from specitout.issues import sync as syncmod  # noqa: E402
from specitout.issues.forge import strip_meta  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402
from specitout.issues.store import Doc, read_doc  # noqa: E402

from test_issues_forge import ForgeBase, git  # noqa: E402


def metadata_comment(**values) -> str:
    """A metadata comment as a person would write one on the forge: only the keys they set."""
    return f"{syncmod.MARKER_LINE}\n\n```json\n{json.dumps(values)}\n```"


class SyncBase(unittest.TestCase):
    kind = "gitea"

    def setUp(self):
        ForgeBase.setUp(self)
        self.forge.labels.update({"in-review": 8, "diagnosed": 9})
        api.sync(self.ctx, project=self.P)

    def tearDown(self):
        ForgeBase.tearDown(self)

    # ── helpers ──
    def wt(self):
        return ForgeBase.wt(self)

    def forge_labels(self, n=1):
        return [lab["name"] for lab in self.forge.issues[n]["labels"]]

    def set_forge_labels(self, names, n=1, by="brian"):
        """A label change made on the forge's own interface."""
        added = [x for x in names if x not in self.forge_labels(n)]
        self.forge.issues[n]["labels"] = [{"name": x} for x in names]
        self.forge.issues[n]["updated_at"] = self.forge.tick()
        self.forge.label_events.setdefault(n, []).extend((x, by) for x in added)

    def forge_meta(self, n=1):
        """The forge's metadata values, folded the way sync folds them."""
        meta = [c for c in self.forge.comments.get(n, [])
                if syncmod.parse_metadata(strip_meta(c["body"])[0]) is not None]
        out = {}
        for c in meta:
            out.update(syncmod.parse_metadata(strip_meta(c["body"])[0]))
        return out

    def discussion(self, n=1):
        """The forge's comments that are not metadata comments, as plain bodies."""
        out = []
        for c in self.forge.comments.get(n, []):
            body = strip_meta(c["body"])[0]
            if syncmod.parse_metadata(body) is None:
                out.append(body)
        return out

    def issue_file(self, n=1):
        return read_doc(self.wt() / f"issue-{n:05d}.md")

    def comment_files(self, n=1):
        return sorted(self.wt().glob(f"issue-{n:05d}-*.md"), key=lambda p: int(p.stem.split("-")[-1]))

    def head(self):
        return git(self.proj, "rev-parse", "issues")


class TestMetadata(SyncBase):
    def test_priority_through_sio_adds_one_metadata_comment_and_keeps_the_body(self):
        body = self.forge.issues[1]["body"]
        before = len(self.forge.comments[1])
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="agent:claude")
        self.assertEqual(self.forge.issues[1]["body"], body, "the forge body is byte-identical")
        self.assertEqual(len(self.forge.comments[1]), before + 1, "exactly one comment added")
        self.assertEqual(self.forge_meta()["priority"], "high")
        self.assertNotIn("sync", api.show(self.ctx, project=self.P, n=1), "nothing left pending")

    def test_a_metadata_comment_added_by_hand_changes_the_branch_and_is_not_a_comment(self):
        files = self.comment_files()
        self.forge.add_comment(1, metadata_comment(priority="low"))
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["priority"], "low")
        self.assertEqual(self.comment_files(), files, "no comment file is created for it")

    def test_the_newest_metadata_comment_wins_key_by_key(self):
        self.forge.add_comment(1, metadata_comment(priority="low", **{"spec-version": "1.2.0"}))
        self.forge.add_comment(1, metadata_comment(priority="critical"))
        api.sync(self.ctx, project=self.P)
        shown = api.show(self.ctx, project=self.P, n=1)
        self.assertEqual((shown["priority"], shown["spec_version"]), ("critical", "1.2.0"))

    def test_the_marker_line_says_who_writes_it_and_how_to_change_it(self):
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="agent:claude")
        first = strip_meta(self.forge.comments[1][-1]["body"])[0].splitlines()[0]
        self.assertIn("written by sync", first)
        self.assertIn("To change these values", first)


class TestOneSideChanges(SyncBase):
    def test_a_label_changed_only_on_the_forge_is_taken(self):
        self.set_forge_labels(["triage", "ui"])
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["triage", "ui"])
        self.assertEqual(out["pulled"], 1)
        self.assertEqual(out["pushed"], 0)

    def test_a_label_changed_only_locally_is_pushed(self):
        api.label(self.ctx, project=self.P, n=1, add=["ui"], actor="agent:claude")
        self.assertEqual(self.forge_labels(), ["triage", "ui"])

    def test_a_body_changed_only_on_the_forge_is_taken_and_its_hidden_block_kept(self):
        _, meta = strip_meta(self.forge.issues[1]["body"])
        self.forge.issues[1]["body"] = "It crashes on launch, every time.\n\n" \
            f"<!-- specitout: {json.dumps(meta)} -->"
        self.forge.issues[1]["updated_at"] = self.forge.tick()
        api.sync(self.ctx, project=self.P)
        body = api.show(self.ctx, project=self.P, n=1, full=True)["body"]
        self.assertEqual(body.strip(), "It crashes on launch, every time.")

    def test_a_body_edited_by_a_person_through_sio_keeps_the_forge_hidden_block(self):
        _, meta = strip_meta(self.forge.issues[1]["body"])
        api.edit(self.ctx, project=self.P, n=1, body="Corrected description.", actor="human:brian")
        visible, after = strip_meta(self.forge.issues[1]["body"])
        self.assertEqual((visible, after), ("Corrected description.", meta))

    def test_closing_on_the_forge_is_taken(self):
        self.forge.issues[1].update({"state": "closed", "closed_at": "2026-09-22T00:00:00Z",
                                     "updated_at": self.forge.tick()})
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["state"], "closed")


class TestAdoption(unittest.TestCase):
    kind = "gitea"

    def setUp(self):
        ForgeBase.setUp(self)

    def tearDown(self):
        ForgeBase.tearDown(self)

    def test_first_two_way_sync_adopts_the_forge_and_a_second_writes_nothing(self):
        api.sync(self.ctx, project=self.P)
        # Rewrite the branch as the earlier one-way sync left it: no baseline anywhere.
        store = self.ctx.store(self.ctx.project(self.P))
        with store.locked():
            doc = store.read_issue(1)
            for k in ("baseline", "pending", "conflicts"):
                doc.values.pop(k, None)
                doc.raw.pop(k, None)
            store.write_issue(doc, "one-way history")
        api.sync(self.ctx, project=self.P, reindex_only=True)
        requests = len(self.forge.requests)
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(out["adopted"], 1)
        writes = [r for r in self.forge.requests[requests:] if r["method"] != "GET"]
        self.assertEqual(writes, [], "the first two-way sync pushes nothing")
        self.assertIn("baseline", store.read_issue(1).values)
        head = git(self.proj, "rev-parse", "issues")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(git(self.proj, "rev-parse", "issues"), head, "a second sync writes nothing")

    def test_a_write_before_the_first_two_way_sync_is_not_lost_to_adoption(self):
        api.sync(self.ctx, project=self.P)
        store = self.ctx.store(self.ctx.project(self.P))
        with store.locked():
            doc = store.read_issue(1)
            doc.values.pop("baseline", None)
            doc.raw.pop("baseline", None)
            store.write_issue(doc, "one-way history")
        self.forge.down = True
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="agent:claude")
        self.forge.down = False
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["priority"], "high")
        self.assertEqual(syncmod.parse_metadata(strip_meta(self.forge.comments[1][-1]["body"])[0])["priority"],
                         "high")


class TestConflicts(SyncBase):
    def make_priority_conflict(self):
        self.forge.down = True
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="agent:claude")
        self.forge.down = False
        self.forge.add_comment(1, metadata_comment(priority="low"))
        return api.sync(self.ctx, project=self.P)["synced"][0]

    def test_both_sides_keep_their_value_and_both_carry_the_diff(self):
        out = self.make_priority_conflict()
        self.assertEqual(out["conflicted"], 1)
        shown = api.show(self.ctx, project=self.P, n=1, full=True)
        self.assertEqual(shown["priority"], "high", "the branch keeps its value")
        self.assertEqual(self.forge_meta()["priority"], "low", "the forge keeps its own")
        self.assertEqual(shown["sync"]["conflicts"], ["priority"], "the issue is marked conflicted")
        local = [c["body"] for c in shown["thread"] if "Sync conflict" in c["body"]]
        remote = [b for b in self.discussion() if "Sync conflict" in b]
        self.assertEqual(len(local), 1)
        self.assertEqual(remote, [local[0].strip()], "the same diff comment on both sides")
        self.assertIn("-high", local[0])
        self.assertIn("+low", local[0])

    def test_a_second_sync_does_not_post_the_conflict_again(self):
        self.make_priority_conflict()
        count = len(self.forge.comments[1])
        api.sync(self.ctx, project=self.P)
        self.assertEqual(len(self.forge.comments[1]), count)

    def test_writing_the_chosen_value_resolves_the_conflict(self):
        self.make_priority_conflict()
        api.edit(self.ctx, project=self.P, n=1, priority="low", actor="human:brian")
        api.sync(self.ctx, project=self.P)
        shown = api.show(self.ctx, project=self.P, n=1)
        self.assertEqual(shown["priority"], "low")
        self.assertNotIn("sync", shown, "the conflict mark is cleared")
        self.assertNotIn("conflicts", self.issue_file().values)

    def test_writing_the_branch_value_again_resolves_it_in_the_branch_favour(self):
        self.make_priority_conflict()
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="human:brian")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(self.forge_meta()["priority"], "high", "the chosen value is pushed")
        self.assertNotIn("sync", api.show(self.ctx, project=self.P, n=1))

    def test_conflicted_issues_can_be_listed(self):
        self.make_priority_conflict()
        listed = api.list_issues(self.ctx, project=self.P, state="all", sync_state="conflicted")
        self.assertEqual([i["id"] for i in listed["issues"]], [1])
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all", sync_state="pending")["count"], 0)

    def test_a_close_reason_conflict_is_settled_by_closing_again_with_the_chosen_reason(self):
        self.forge.down = True
        api.close(self.ctx, project=self.P, n=1, reason="not_planned", actor="human:brian")
        self.forge.down = False
        self.forge.issues[1].update({"state": "closed", "updated_at": self.forge.tick()})
        self.forge.add_comment(1, metadata_comment(**{"state-reason": "completed"}))
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["sync"]["conflicts"], ["state-reason"])
        api.close(self.ctx, project=self.P, n=1, reason="not_planned", actor="human:brian")
        api.sync(self.ctx, project=self.P)
        self.assertNotIn("sync", api.show(self.ctx, project=self.P, n=1))
        self.assertEqual(self.forge_meta()["state-reason"], "not_planned")

    def test_a_body_changed_on_both_sides_is_a_conflict(self):
        self.forge.down = True
        api.edit(self.ctx, project=self.P, n=1, body="Local wording.", actor="human:brian")
        self.forge.down = False
        _, meta = strip_meta(self.forge.issues[1]["body"])
        self.forge.issues[1]["body"] = f"Forge wording.\n\n<!-- specitout: {json.dumps(meta)} -->"
        self.forge.issues[1]["updated_at"] = self.forge.tick()
        api.sync(self.ctx, project=self.P)
        shown = api.show(self.ctx, project=self.P, n=1, full=True)
        self.assertEqual(shown["body"].strip(), "Local wording.")
        self.assertTrue(strip_meta(self.forge.issues[1]["body"])[0].startswith("Forge wording."))
        self.assertEqual(shown["sync"]["conflicts"], ["body"])


class TestComments(SyncBase):
    def test_comments_on_both_sides_take_the_forge_order(self):
        self.forge.down = True
        api.comment(self.ctx, project=self.P, n=1, body="Local note.", actor="agent:claude")
        self.forge.down = False
        self.forge.add_comment(1, "Forge note.")
        api.sync(self.ctx, project=self.P)
        bodies = [read_doc(p).body.strip() for p in self.comment_files()]
        self.assertEqual(bodies[-2:], ["Forge note.", "Local note."], "the forge's comment first")
        self.assertEqual(self.discussion()[-2:], ["Forge note.", "Local note."])
        self.assertIsNotNone(read_doc(self.comment_files()[-1]).values.get("forge-id"))

    def test_a_pushed_comment_is_never_renumbered(self):
        api.comment(self.ctx, project=self.P, n=1, body="Pushed at once.", actor="agent:claude")
        before = {p.name: read_doc(p).values.get("forge-id") for p in self.comment_files()}
        self.forge.add_comment(1, "Later.")
        api.sync(self.ctx, project=self.P)
        after = {p.name: read_doc(p).values.get("forge-id") for p in self.comment_files()}
        self.assertEqual({k: after[k] for k in before}, before)

    def test_a_comment_pushed_but_not_recorded_is_not_imported_twice(self):
        # A sync that pushed a comment and stopped before stamping its forge id.
        api.comment(self.ctx, project=self.P, n=1, body="Once only.", actor="agent:claude")
        store = self.ctx.store(self.ctx.project(self.P))
        last = self.comment_files()[-1]
        with store.locked():
            doc = read_doc(last)
            doc.values.pop("forge-id")
            store.write_comment(doc, "lose the forge id", new=False)
        api.sync(self.ctx, project=self.P)
        self.assertEqual(self.discussion().count("Once only."), 1)
        self.assertEqual([read_doc(p).body.strip() for p in self.comment_files()].count("Once only."), 1)


class TestForgeDown(SyncBase):
    def test_label_and_comment_succeed_show_pending_and_reach_the_forge_later(self):
        self.forge.down = True
        out = api.label(self.ctx, project=self.P, n=1, add=["ui"], actor="agent:claude")
        self.assertTrue(out["sync"]["pending"])
        api.comment(self.ctx, project=self.P, n=1, body="Written offline.", actor="agent:claude")
        shown = api.show(self.ctx, project=self.P, n=1)
        self.assertIn("labels", shown["sync"]["pending"])
        self.assertTrue(any(x.startswith("comment-") for x in shown["sync"]["pending"]))
        with self.assertRaises(IssueError):
            api.sync(self.ctx, project=self.P)
        status = api.sync_status(self.ctx, project=self.P)["projects"][0]
        self.assertIn("503", status["error"])
        self.assertEqual(status["pending"], 1)
        self.forge.down = False
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(self.forge_labels(), ["triage", "ui"])
        self.assertIn("Written offline.", self.discussion())
        self.assertEqual(out["pending"], 0)
        self.assertNotIn("sync", api.show(self.ctx, project=self.P, n=1))
        self.assertIsNone(api.sync_status(self.ctx, project=self.P)["projects"][0]["error"],
                          "a successful sync clears the failure")

    def test_creating_an_issue_with_the_forge_down_fails(self):
        self.forge.down = True
        with self.assertRaises(IssueError):
            api.create(self.ctx, project=self.P, title="x", issue_type="bug", actor="human:brian")

    def test_listing_after_a_sync_makes_no_request(self):
        before = len(self.forge.requests)
        api.list_issues(self.ctx, project=self.P, state="all")
        api.show(self.ctx, project=self.P, n=1, full=True)
        self.assertEqual(len(self.forge.requests), before)


class TestGates(SyncBase):
    def test_a_second_lifecycle_label_is_refused_restored_and_explained(self):
        self.set_forge_labels(["triage", "ready"])
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(out["refused"], 1)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["triage"], "not imported")
        self.assertEqual(self.forge_labels(), ["triage"], "the forge is restored")
        refusal = [b for b in self.discussion() if "Sync refused" in b]
        self.assertEqual(len(refusal), 1)
        self.assertIn("2 lifecycle labels", refusal[0])

    def test_approved_set_by_the_agent_account_is_refused(self):
        api.label(self.ctx, project=self.P, n=1, set_label="in-review", actor="agent:claude")
        self.set_forge_labels(["approved"], by=self.forge.login)
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(out["refused"], 1)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "in-review")
        self.assertEqual(self.forge_labels(), ["in-review"])

    def test_approved_set_by_a_person_on_the_forge_is_taken(self):
        api.label(self.ctx, project=self.P, n=1, set_label="in-review", actor="agent:claude")
        self.set_forge_labels(["approved"], by="brian")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "approved")

    def test_removing_spec_refs_from_an_implementation_issue_is_refused(self):
        api.create(self.ctx, project=self.P, title="Export", issue_type="feature",
                   spec_refs=["app/x.md"], actor="agent:claude")
        self.forge.add_comment(3, metadata_comment(**{"spec-refs": []}))
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(out["refused"], 1)
        self.assertEqual(api.show(self.ctx, project=self.P, n=3)["spec_refs"], ["app/x.md"])
        self.assertEqual(self.forge_meta(3)["spec-refs"], ["app/x.md"], "the forge is restored")

    def test_pull_only_refuses_without_writing_to_the_forge(self):
        self.set_forge_labels(["triage", "ready"])
        before = len(self.forge.requests)
        out = api.sync(self.ctx, project=self.P, pull_only=True)["synced"][0]
        self.assertEqual(out["refused"], 1)
        self.assertEqual([r for r in self.forge.requests[before:] if r["method"] != "GET"], [])


class TestQueueLock(SyncBase):
    def test_a_held_issue_takes_forge_comments_but_not_its_label_until_released(self):
        api.label(self.ctx, project=self.P, n=1, set_label="diagnosed", actor="agent:claude")
        held = api.enqueue(self.ctx, project=self.P, ids=[1], action="implement", actor="human:brian")
        self.set_forge_labels(["diagnosed", "ui"])
        self.forge.add_comment(1, "Meanwhile on the forge.")
        out = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual(out["frozen"], 1)
        shown = api.show(self.ctx, project=self.P, n=1, full=True)
        self.assertEqual(shown["labels"], ["diagnosed"], "the label waits on the forge")
        self.assertIn("Meanwhile on the forge.", [c["body"].strip() for c in shown["thread"]],
                      "forge comments are always taken")
        api.cancel(self.ctx, project=self.P, run=held["run"], actor="human:brian")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["diagnosed", "ui"])


class TestEfficiency(SyncBase):
    def test_an_unchanged_issue_costs_no_comment_fetch(self):
        api.sync(self.ctx, project=self.P)
        before = len(self.forge.requests)
        api.sync(self.ctx, project=self.P)
        fetched = [r for r in self.forge.requests[before:] if r["path"].endswith("/comments")]
        self.assertEqual(fetched, [])

    def test_losing_the_database_reproduces_the_same_results(self):
        before = api.list_issues(self.ctx, project=self.P, state="all")
        self.ctx.close()
        Path(self.tmp / "s" / "issues.sqlite").unlink()
        self.ctx = api.Context(__import__("specitout.config", fromlist=["load_config"]).load_config(),
                               workspaces_path=self.tmp / "none.json")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all"), before)


class TestCommandLine(SyncBase):
    def test_status_and_pull_only(self):
        from specitout import sio
        code, out = sio.run(["issues", "sync", "--status", "--project", self.P])
        self.assertEqual(code, 0)
        status = out["projects"][0]
        self.assertEqual((status["backend"], status["pending"], status["conflicted"]), ("gitea", 0, 0))
        self.assertIsNotNone(status["last_success"])
        self.set_forge_labels(["triage", "ui"])
        before = len(self.forge.requests)
        code, out = sio.run(["issues", "sync", "--pull-only", "--project", self.P])
        self.assertEqual(code, 0)
        self.assertTrue(out["synced"][0]["pull_only"])
        self.assertEqual(out["synced"][0]["pulled"], 1)
        self.assertEqual([r for r in self.forge.requests[before:] if r["method"] != "GET"], [])
        with self.assertRaises(sio.UsageError):
            sio.run(["issues", "sync", "--pull-only", "--reindex", "--project", self.P])

    def test_pull_only_leaves_a_local_change_pending(self):
        from specitout import sio
        self.forge.down = True
        api.edit(self.ctx, project=self.P, n=1, priority="low", actor="agent:claude")
        self.forge.down = False
        code, out = sio.run(["issues", "sync", "--pull-only", "--project", self.P])
        self.assertEqual(out["synced"][0]["pending"], 1)
        self.assertNotIn("priority", self.forge_meta())


class TestFrontmatterRoundTrip(unittest.TestCase):
    def test_baseline_and_conflicts_survive_a_rewrite(self):
        from specitout.issues import frontmatter as fmx
        from specitout.issues.model import ISSUE_KEY_ORDER
        values = {"id": 1, "title": "t", "baseline": {"title": "t", "priority": None, "labels": ["a", "b"],
                                                      "links": [{"rel": "filed-from", "target": "X#1"}],
                                                      "body": "sha256:ab"},
                  "conflicts": {"body": "two\nlines: yes", "spec-version": "1.2.0"},
                  "pending": ["labels", "comment-3"]}
        text = fmx.render(ISSUE_KEY_ORDER, values, {}, "Body.")
        got, _ = fmx.parse(fmx.split(text)[0])
        self.assertEqual(got, values)
        self.assertEqual(Doc(values=got).values["baseline"]["priority"], None)


if __name__ == "__main__":
    unittest.main()
