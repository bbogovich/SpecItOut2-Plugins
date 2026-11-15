"""Spec 1.4.0 issue-client rules — project kind (R-ISSUE-009), declared topical labels
(R-ISSUE-010), automatic feedback (R-ISSUE-011), anchors (R-DOC-004/006) and page notes
(R-DOC-008..010). Throwaway git repos only.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_local import PY_ROOT, LocalBase, git  # noqa: E402

from specitout.issues import api  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402
from specitout.issues.store import LocalStore  # noqa: E402

ANCHOR = {"page": "app/monitoring.md",
          "heading-path": ["Vault query viewer and telemetry", "R-MON-004 — Node-link diagram"],
          "block": {"type": "paragraph", "index": 2},
          "quote": "Selecting a query MUST display a node-link diagram of the notes it retrieved and the",
          "spec-version": "1.4.0"}


def anchor(**changes):
    out = json.loads(json.dumps(ANCHOR))
    out.update(changes)
    return out


class SpecBase(LocalBase):
    KIND = "specification"
    LABELS = [{"name": "app", "description": "App requirements"},
              {"name": "process", "description": "The SDD process"}]

    def req(self, title="New req", actor="human:brian", **kw):
        return api.create(self.ctx, project=self.P, title=title, issue_type=kw.pop("issue_type", "requirement"),
                          actor=actor, **kw)

    def lifecycle(self, n=1):
        return api.show(self.ctx, project=self.P, n=n)["lifecycle"]

    def last_commit_message(self, ref="issues"):
        return git(self.proj, "log", "-1", "--format=%B", ref)

    def notes_dir(self) -> Path:
        return self.wt().parent / "notes"


# ── R-ISSUE-009: project kind ─────────────────────────────────────────────────

class TestKindSpecification(SpecBase):
    def test_specification_project_refuses_implementation_type(self):
        with self.assertRaisesRegex(IssueError, "not an issue type of a specification project"):
            api.create(self.ctx, project=self.P, title="x", issue_type="feature",
                       spec_refs=["app/x.md"], actor="human:brian")

    def test_specification_project_refuses_implementation_lifecycle(self):
        self.req()
        with self.assertRaisesRegex(IssueError, "not a lifecycle label of a specification project"):
            api.label(self.ctx, project=self.P, n=1, set_label="in-progress", actor="human:brian")

    def test_spec_types_do_not_require_spec_ref(self):
        for t in ("requirement", "revision", "correction", "clarification"):
            out = self.req(title=f"A {t}", issue_type=t, actor="agent:claude")
            self.assertEqual(out["created"]["type"], t)

    def test_clarification_has_the_correction_lifecycle(self):
        self.req(issue_type="clarification")
        api.label(self.ctx, project=self.P, n=1, set_label="under-review", actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "after a human has set 'approved'"):
            api.label(self.ctx, project=self.P, n=1, set_label="applied", actor="agent:claude")
        api.label(self.ctx, project=self.P, n=1, set_label="approved", actor="human:brian")
        api.label(self.ctx, project=self.P, n=1, set_label="applied", actor="agent:claude")
        self.assertEqual(self.lifecycle(), "applied")


class TestKindImplementation(LocalBase):
    def test_implementation_project_refuses_specification_types(self):
        for t in ("requirement", "clarification"):
            with self.assertRaisesRegex(IssueError, "not an issue type of an implementation project"):
                api.create(self.ctx, project=self.P, title="x", issue_type=t, actor="human:brian")

    def test_implementation_project_refuses_specification_lifecycle(self):
        self.feature()
        with self.assertRaisesRegex(IssueError, "not a lifecycle label of an implementation project"):
            api.label(self.ctx, project=self.P, n=1, set_label="applied", actor="human:brian")

    def test_shared_lifecycle_labels_are_valid(self):
        self.feature()
        api.label(self.ctx, project=self.P, n=1, set_label="needs-clarification", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "needs-clarification")


class TestKindMissing(LocalBase):
    def write_sdd(self, **sdd):
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps({"forge": "none", "project": "Demo", **sdd}))

    def test_missing_kind_is_reported_as_misconfigured(self):
        self.feature()
        self.write_sdd()
        for call in (lambda: self.feature(),
                     lambda: api.label(self.ctx, project=self.P, n=1, set_label="ready", actor="agent:claude"),
                     lambda: api.comment(self.ctx, project=self.P, n=1, body="x", actor="human:brian"),
                     lambda: api.labels(self.ctx, project=self.P)):
            with self.assertRaisesRegex(IssueError, "misconfigured.*has no 'kind'"):
                call()

    def test_unknown_kind_is_misconfigured(self):
        self.write_sdd(kind="both")
        with self.assertRaisesRegex(IssueError, "misconfigured.*has kind 'both'"):
            self.feature()

    def test_reads_do_not_depend_on_kind(self):
        self.feature()
        self.write_sdd()
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all")["count"], 1)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["id"], 1)


# ── R-ISSUE-010: declared topical labels ──────────────────────────────────────

class TestDeclaredLabels(LocalBase):
    def test_labels_lists_the_declared_set_and_the_kinds_lifecycle(self):
        out = api.labels(self.ctx, project=self.P)
        self.assertEqual(out["labels"], self.LABELS)
        self.assertEqual((out["kind"], out["source"], out["count"]), ("implementation", "sdd.json", 2))
        self.assertIn("in-progress", out["lifecycle"])
        self.assertIn("triage", out["lifecycle"])
        # Shared since 1.9.0: an agent-filed issue waits for a person in either repository.
        self.assertIn("under-review", out["lifecycle"])
        self.assertNotIn("applied", out["lifecycle"])

    def test_undeclared_label_refused_naming_the_declared_set(self):
        self.feature()
        with self.assertRaisesRegex(IssueError, r"UI not declared.*declared topical labels: ui, docs"):
            api.label(self.ctx, project=self.P, n=1, add=["UI"], actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "user-interface not declared"):
            self.feature(labels=["user-interface"])
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["under-review"])

    def test_declared_labels_add_and_remove_leave_lifecycle(self):
        self.feature(labels=["docs"])
        api.label(self.ctx, project=self.P, n=1, add=["ui"], remove=["docs"], actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["under-review", "ui"])

    def test_a_project_declaring_no_labels_says_how_to(self):
        sdd = json.loads((self.proj / ".specitout" / "sdd.json").read_text())
        del sdd["labels"]
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(sdd))
        self.assertEqual(api.labels(self.ctx, project=self.P)["labels"], [])
        with self.assertRaisesRegex(IssueError, r"declare them in \.specitout/sdd\.json"):
            self.feature(labels=["ui"])

    def test_malformed_labels_are_misconfigured(self):
        sdd = json.loads((self.proj / ".specitout" / "sdd.json").read_text())
        sdd["labels"] = ["ui"]
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(sdd))
        with self.assertRaisesRegex(IssueError, "misconfigured.*'labels'"):
            api.labels(self.ctx, project=self.P)


# ── R-ISSUE-011: a human comment on an open specification issue is feedback ───

class TestAutomaticFeedback(SpecBase):
    def at(self, label, **kw):
        self.req(labels=["app"], **kw)
        if label != "triage":
            if label in ("applied",):
                api.label(self.ctx, project=self.P, n=1, set_label="approved", actor="human:brian")
            api.label(self.ctx, project=self.P, n=1, set_label=label, actor="human:brian")

    def test_human_comment_sets_feedback_provided_in_two_commits(self):
        self.at("under-review")
        before = self.branch_commits()
        out = api.comment(self.ctx, project=self.P, n=1, body="Tighten the wording.", actor="human:brian")
        self.assertEqual(self.branch_commits() - before, 2, "the comment and the label change are separate commits")
        self.assertEqual(out["lifecycle_changed"]["from"], "under-review")
        self.assertEqual(out["lifecycle_changed"]["to"], "feedback-provided")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["feedback-provided", "app"])
        log = git(self.proj, "log", "-2", "--format=%B%x00", "issues").split("\x00")
        self.assertIn("feedback-provided", log[0])
        self.assertIn("Actor: human:brian", log[0])
        self.assertIn("comment 1", log[1])
        self.assertIn("Actor: human:brian", log[1])

    def test_protected_labels_are_left_alone(self):
        for label in ("approved", "applied", "deferred"):
            with self.subTest(label=label):
                self.tearDown()
                self.setUp()
                self.at(label)
                before = self.branch_commits()
                out = api.comment(self.ctx, project=self.P, n=1, body="Noted.", actor="human:brian")
                self.assertNotIn("lifecycle_changed", out)
                self.assertEqual(self.lifecycle(), label)
                self.assertEqual(self.branch_commits() - before, 1)

    def test_agent_comment_never_changes_the_label(self):
        self.at("under-review")
        out = api.comment(self.ctx, project=self.P, n=1, body="Proposed wording: ...", actor="agent:claude")
        self.assertNotIn("lifecycle_changed", out)
        self.assertEqual(self.lifecycle(), "under-review")

    def test_closed_issue_is_not_reopened_into_feedback(self):
        self.at("under-review")
        api.close(self.ctx, project=self.P, n=1, reason="not_planned", actor="human:brian")
        api.comment(self.ctx, project=self.P, n=1, body="For the record.", actor="human:brian")
        self.assertEqual(self.lifecycle(), "under-review")

    def test_already_at_feedback_provided_makes_no_second_commit(self):
        self.at("feedback-provided")
        before = self.branch_commits()
        api.comment(self.ctx, project=self.P, n=1, body="More.", actor="human:brian")
        self.assertEqual(self.branch_commits() - before, 1)

    def test_from_triage(self):
        self.at("triage")
        api.comment(self.ctx, project=self.P, n=1, body="Yes, needed.", actor="human:brian")
        self.assertEqual(self.lifecycle(), "feedback-provided")


class TestFeedbackNotOnImplementation(LocalBase):
    def test_human_comment_on_implementation_issue_leaves_label(self):
        self.feature()
        api.label(self.ctx, project=self.P, n=1, set_label="in-progress", actor="agent:claude")
        before = self.branch_commits()
        out = api.comment(self.ctx, project=self.P, n=1, body="Looks good.", actor="human:brian")
        self.assertNotIn("lifecycle_changed", out)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "in-progress")
        self.assertEqual(self.branch_commits() - before, 1)


# ── R-DOC-004/006: anchors ────────────────────────────────────────────────────

class TestAnchors(SpecBase):
    def test_anchor_is_stored_in_the_format_pages_layout(self):
        out = self.req(issue_type="correction", anchor=ANCHOR)
        self.assertEqual(out["created"]["anchor"], ANCHOR)
        text = (self.wt() / "issue-00001.md").read_text()
        self.assertIn("\nanchor:\n  page: app/monitoring.md\n  heading-path: [", text)
        self.assertIn("\n  block: {type: paragraph, index: 2}\n", text)
        self.assertIn("\n  spec-version: 1.4.0\n", text)
        self.assertIn("\nspec-version: 1.4.0\n", text, "the issue's spec-version defaults to the anchor's")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["anchor"], ANCHOR)

    def test_anchor_survives_later_rewrites(self):
        self.req(issue_type="correction", anchor=ANCHOR)
        api.label(self.ctx, project=self.P, n=1, set_label="under-review", add=["app"], actor="agent:claude")
        api.edit(self.ctx, project=self.P, n=1, title="Retitled", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["anchor"], ANCHOR)

    def test_unanchored_issue_has_no_anchor_key(self):
        self.req()
        self.assertNotIn("anchor", api.show(self.ctx, project=self.P, n=1))
        self.assertNotIn("anchor:", (self.wt() / "issue-00001.md").read_text())

    def test_list_by_anchor_page_returns_open_anchored_issues_without_bodies(self):
        self.req(title="On page", issue_type="correction", anchor=ANCHOR, body="SECRET BODY")
        self.req(title="Other page", issue_type="correction", anchor=anchor(page="app/issues.md"))
        self.req(title="Unanchored")
        self.req(title="Closed on page", issue_type="correction", anchor=ANCHOR)
        api.close(self.ctx, project=self.P, n=4, reason="completed", actor="human:brian")
        out = api.list_issues(self.ctx, project=self.P, anchor_page="app/monitoring.md")
        self.assertEqual([i["id"] for i in out["issues"]], [1])
        self.assertEqual(out["issues"][0]["anchor"], ANCHOR)
        self.assertNotIn("SECRET BODY", json.dumps(out))

    def test_anchored_listing_reads_no_issue_files(self):
        self.req(issue_type="correction", anchor=ANCHOR)
        api.list_issues(self.ctx, project=self.P)   # first read indexes the project
        with mock.patch.object(LocalStore, "read_issue", side_effect=AssertionError("read a file")), \
                mock.patch.object(LocalStore, "read_comments", side_effect=AssertionError("read a file")):
            out = api.list_issues(self.ctx, project=self.P, anchor_page="app/monitoring.md")
        self.assertEqual(out["count"], 1)

    def test_rebuilt_index_reproduces_anchored_listing(self):
        self.req(issue_type="correction", anchor=ANCHOR)
        before = api.list_issues(self.ctx, project=self.P, anchor_page="app/monitoring.md")
        self.ctx.conn.execute("DELETE FROM anchors")
        self.ctx.conn.commit()
        api.sync(self.ctx, project=self.P, reindex_only=True)
        self.assertEqual(api.list_issues(self.ctx, project=self.P, anchor_page="app/monitoring.md"), before)

    def test_invalid_anchors_are_refused(self):
        bad = {
            "missing page": {k: v for k, v in ANCHOR.items() if k != "page"},
            "unknown key": anchor(extra=1),
            "heading-path not a list": anchor(**{"heading-path": "Vault"}),
            "block type": anchor(block={"type": "sentence", "index": 0}),
            "negative index": anchor(block={"type": "paragraph", "index": -1}),
            "index not int": anchor(block={"type": "paragraph", "index": "2"}),
            "quote too long": anchor(quote="x" * 201),
            "quote multi-line": anchor(quote="a\nb"),
            "spec-version": anchor(**{"spec-version": "latest"}),
            "absolute page": anchor(page="/etc/passwd"),
            "escaping page": anchor(page="../secrets.md"),
            "not an object": ["app/monitoring.md"],
        }
        for why, a in bad.items():
            with self.subTest(why=why), self.assertRaises(IssueError):
                self.req(issue_type="correction", anchor=a)
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all")["count"], 0)


# ── R-DOC-008..010: page notes ────────────────────────────────────────────────

class TestNotes(SpecBase):
    def add(self, body="Worth revisiting.", actor="human:brian", page="app/monitoring.md", a=None):
        return api.notes_add(self.ctx, project=self.P, page=page, anchor=a or anchor(page=page),
                             body=body, actor=actor)

    def snapshot_all(self) -> dict:
        root = self.wt().parent
        return {str(f.relative_to(root)): f.read_bytes() for f in root.rglob("*.md") if ".git" not in f.parts}

    def test_add_creates_exactly_one_new_file_and_modifies_none(self):
        self.req()
        self.add()
        before, commits = self.snapshot_all(), self.branch_commits()
        out = self.add(body="Second thought.", actor="agent:claude")
        after = self.snapshot_all()
        self.assertEqual(set(after) - set(before), {"notes/note-00002.md"})
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertEqual(self.branch_commits() - commits, 1)
        self.assertIn("Actor: agent:claude", self.last_commit_message())
        self.assertEqual(out["file"], "notes/note-00002.md")

    def test_note_file_follows_the_format(self):
        self.add()
        text = (self.notes_dir() / "note-00001.md").read_text()
        self.assertTrue(text.startswith("---\nid: 1\npage: app/monitoring.md\nanchor:\n  page: app/monitoring.md\n"))
        self.assertIn("\npromoted-to:\ncreated: ", text)
        self.assertIn("\ncreated-by: human:brian\n---\n\nWorth revisiting.\n", text)
        self.assertNotIn("labels", text)
        self.assertNotIn("state", text)

    def test_list_is_by_page_with_anchors(self):
        self.add(body="one")
        self.add(body="elsewhere", page="app/issues.md")
        self.add(body="two")
        out = api.notes_list(self.ctx, project=self.P, page="app/monitoring.md")
        self.assertEqual([n["body"].strip() for n in out["notes"]], ["one", "two"])
        self.assertEqual(out["notes"][0]["anchor"], ANCHOR)
        self.assertIsNone(out["notes"][0]["promoted_to"])

    def test_list_reads_the_index_not_the_notes(self):
        self.add()
        api.notes_list(self.ctx, project=self.P, page="app/monitoring.md")   # first read indexes the project
        with mock.patch.object(LocalStore, "read_note", side_effect=AssertionError("read a note file")):
            self.assertEqual(api.notes_list(self.ctx, project=self.P, page="app/monitoring.md")["count"], 1)

    def test_stale_notes_index_is_rebuilt_from_the_branch(self):
        self.add()
        self.ctx.conn.execute("DELETE FROM notes")
        self.ctx.conn.commit()
        self.assertEqual(api.notes_list(self.ctx, project=self.P, page="app/monitoring.md")["count"], 1)

    def test_add_validation(self):
        with self.assertRaisesRegex(IssueError, "anchor is on page"):
            self.add(page="app/issues.md", a=ANCHOR)
        with self.assertRaisesRegex(IssueError, "body is required"):
            self.add(body="  ")
        with self.assertRaisesRegex(IssueError, "invalid anchor"):
            self.add(a=anchor(block={"type": "paragraph"}))
        with self.assertRaisesRegex(IssueError, "requires an actor"):
            self.add(actor=None)
        self.assertFalse(self.notes_dir().exists() and list(self.notes_dir().iterdir()))

    def test_nobody_edits_a_note(self):
        self.add()
        before = self.snapshot_all()
        with self.assertRaisesRegex(IssueError, "agents never edit notes"):
            api.notes_edit(self.ctx, project=self.P, n=1, body="rewritten", actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "never edited, by anyone"):
            api.notes_edit(self.ctx, project=self.P, n=1, body="rewritten", actor="human:brian")
        self.assertEqual(self.snapshot_all(), before)

    def test_promote_creates_linked_anchored_issue_and_sets_promoted_to_once(self):
        self.req(title="Existing")
        self.add(body="The diagram needs its own panel.")
        note_before = (self.notes_dir() / "note-00001.md").read_text()
        commits = self.branch_commits()
        out = api.notes_promote(self.ctx, project=self.P, n=1, issue_type="requirement",
                                title="Diagram panel", labels=["app"], actor="agent:claude")
        self.assertEqual(self.branch_commits() - commits, 2)
        self.assertEqual(len(out["commits"]), 2)
        n = out["issue"]["id"]
        self.assertEqual(n, 2)
        shown = api.show(self.ctx, project=self.P, n=n, full=True)
        self.assertEqual(shown["anchor"], ANCHOR)
        self.assertEqual(shown["links"], [{"rel": "promoted-from", "target": "note:1"}])
        self.assertEqual(shown["body"].strip(), "The diagram needs its own panel.")
        self.assertEqual(shown["labels"], ["under-review", "app"])
        self.assertEqual(out["note"]["promoted_to"], n)
        note_after = (self.notes_dir() / "note-00001.md").read_text()
        self.assertEqual(note_after, note_before.replace("\npromoted-to:\n", f"\npromoted-to: {n}\n"),
                         "promoted-to is the only change made to the note")
        with self.assertRaisesRegex(IssueError, "already promoted to issue #2"):
            api.notes_promote(self.ctx, project=self.P, n=1, issue_type="requirement", title="again",
                              actor="human:brian")
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all")["count"], 2)

    def test_promote_types(self):
        self.add()
        for t in ("revision", "feature"):
            with self.assertRaisesRegex(IssueError, "promoted to one of correction, requirement, clarification"):
                api.notes_promote(self.ctx, project=self.P, n=1, issue_type=t, title="x", actor="human:brian")
        with self.assertRaisesRegex(IssueError, "note 9 does not exist"):
            api.notes_promote(self.ctx, project=self.P, n=9, issue_type="correction", title="x", actor="human:brian")

    def test_interrupted_promotion_is_completed_not_duplicated(self):
        self.add()
        # The first half of a promotion that never reached its second commit.
        self.req(issue_type="correction", anchor=ANCHOR, links=[{"rel": "promoted-from", "target": "note:1"}])
        out = api.notes_promote(self.ctx, project=self.P, n=1, issue_type="correction", title="x",
                                actor="human:brian")
        self.assertIn("resumed", out)
        self.assertEqual(out["note"]["promoted_to"], 1)
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all")["count"], 1)

    def test_notes_reindex_reproduces(self):
        self.add(body="a")
        api.notes_promote(self.ctx, project=self.P, n=1, issue_type="correction", title="x", actor="human:brian")
        before = api.notes_list(self.ctx, project=self.P, page="app/monitoring.md")
        api.sync(self.ctx, project=self.P, reindex_only=True)
        self.assertEqual(api.notes_list(self.ctx, project=self.P, page="app/monitoring.md"), before)


class TestNotesOnImplementation(LocalBase):
    # Since 1.17.0 notes serve implementation sites too (R-DOC-010); see test_issues_spec124.
    def test_a_note_on_an_implementation_project_promotes_only_to_a_bug(self):
        api.notes_add(self.ctx, project=self.P, page="app/monitoring.md", anchor=ANCHOR, body="x",
                      actor="human:brian")
        self.assertEqual(api.notes_list(self.ctx, project=self.P, page="app/monitoring.md")["count"], 1)
        with self.assertRaisesRegex(IssueError, "promoted to one of bug in an implementation project"):
            api.notes_promote(self.ctx, project=self.P, n=1, issue_type="correction", title="x",
                              actor="human:brian")


# ── CLI surface ───────────────────────────────────────────────────────────────

class TestCli(SpecBase):
    def sio(self, *args, actor="human:brian"):
        env = {**os.environ, "PYTHONPATH": str(PY_ROOT), "SPECITOUT_ACTOR": actor}
        r = subprocess.run([sys.executable, "-m", "specitout.sio", *args], cwd=self.proj,
                           capture_output=True, text=True, env=env)
        return r.returncode, json.loads(r.stdout)

    def test_labels_anchor_and_notes_commands(self):
        code, out = self.sio("issues", "labels")
        self.assertEqual((code, [x["name"] for x in out["labels"]]), (0, ["app", "process"]))
        code, out = self.sio("issues", "create", "--title", "t", "--type", "correction",
                             "--anchor-json", json.dumps(ANCHOR))
        self.assertEqual((code, out["created"]["anchor"]), (0, ANCHOR))
        code, out = self.sio("issues", "list", "--anchor-page", "app/monitoring.md")
        self.assertEqual((code, out["count"]), (0, 1))
        code, out = self.sio("notes", "add", "--page", "app/monitoring.md", "--anchor-json", json.dumps(ANCHOR),
                             "--body", "A note.")
        self.assertEqual((code, out["created"]["id"]), (0, 1))
        code, out = self.sio("notes", "list", "--page", "app/monitoring.md")
        self.assertEqual((code, out["count"]), (0, 1))
        code, out = self.sio("notes", "edit", "1", "--body", "x", actor="agent:claude")
        self.assertEqual(code, 1)
        self.assertIn("agents never edit notes", out["error"])
        code, out = self.sio("notes", "promote", "1", "--type", "clarification", "--title", "Q")
        self.assertEqual((code, out["issue"]["id"], out["note"]["promoted_to"]), (0, 2, 2))

    def test_bad_anchor_json_is_a_usage_error(self):
        code, out = self.sio("issues", "create", "--title", "t", "--type", "correction", "--anchor-json", "{nope")
        self.assertEqual(code, 2)
        self.assertIn("--anchor-json is not valid JSON", out["error"])
        code, out = self.sio("notes", "promote", "1", "--type", "revision", "--title", "t")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
