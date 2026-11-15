"""Spec 1.24.0 sync (#59) — the client side of R-ISSUE-018, R-ISSUE-022, R-ISSUE-029,
R-DOC-010 and R-DOC-012.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_local import LocalBase, git  # noqa: E402
from test_issues_queue import QueueBase, dead_pid  # noqa: E402

from specitout import sio  # noqa: E402
from specitout.issues import api  # noqa: E402
from specitout.issues import project as projmod  # noqa: E402
from specitout.issues import workqueue as wq  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


def run_cli(*argv) -> tuple[int, dict]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = sio.main(list(argv))
    return code, json.loads(buf.getvalue())


class TestUnsupportedBackend(LocalBase):
    """R-ISSUE-022: without GitLab support, a gitlab project is reported as unsupported —
    never as forge-less and never as unconfigured."""

    def gitlab_project(self) -> Path:
        other = self.tmp / "gl"
        other.mkdir()
        git(other, "init", "-q", "-b", "main")
        (other / ".specitout").mkdir()
        (other / ".specitout" / "sdd.json").write_text(json.dumps(
            {"forge": "gitlab", "owner": "group", "repo": "proj", "kind": "implementation"}))
        return other

    def test_a_gitlab_project_is_reported_as_an_unsupported_backend(self):
        gl = self.gitlab_project()
        with self.assertRaises(projmod.UnsupportedBackend) as err:
            api.list_issues(self.ctx, project=str(gl))
        self.assertIn("unsupported", str(err.exception))
        self.assertNotIn("not configured", str(err.exception))
        self.assertEqual(err.exception.details["backend"], "gitlab")
        self.assertEqual(err.exception.details["backend_status"], "unsupported")

    def test_the_cli_error_document_names_the_backend_as_unsupported(self):
        gl = self.gitlab_project()
        code, out = run_cli("issues", "list", "--project", str(gl))
        self.assertEqual(code, 1)
        self.assertEqual(out["backend"], "gitlab")
        self.assertEqual(out["backend_status"], "unsupported")

    def test_an_unknown_forge_is_still_a_misconfiguration(self):
        gl = self.gitlab_project()
        (gl / ".specitout" / "sdd.json").write_text(json.dumps({"forge": "bitbucket", "kind": "implementation"}))
        with self.assertRaises(IssueError) as err:
            api.list_issues(self.ctx, project=str(gl))
        self.assertNotIsInstance(err.exception, projmod.UnsupportedBackend)
        self.assertIn("unknown forge", str(err.exception))

    def test_a_workspace_lists_its_other_members_and_reports_the_unsupported_one(self):
        gl = self.gitlab_project()
        self.ws_path.write_text(json.dumps({"version": 1, "workspaces": [{
            "id": "WS-1", "name": "DemoSpace", "specification": {"path": str(self.proj)},
            "implementations": [{"path": str(gl)}]}]}))
        self.feature()
        out = api.list_issues(self.ctx, workspace="DemoSpace")
        self.assertEqual(out["count"], 1)
        self.assertEqual([u["backend"] for u in out["unsupported"]], ["gitlab"])


class TestSettleOnRead(QueueBase):
    """R-ISSUE-018: process liveness is a hint, never a verdict."""

    def gone_run_entry(self):
        n = self.ready()
        run = wq.new_run_id(api.now(), pid=dead_pid())
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian", run=run)
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        return n, run

    def write_label_as_an_old_client(self, n, lab):
        """The outcome written, the finish lost — what an older client or a crash leaves."""
        time.sleep(1.1)   # strictly after the entry was queued (one-second timestamps)

        def apply(values, _doc):
            values["labels"] = [lab]
        api._mutate_local(self.ctx, self.ctx.project(self.P), n, "agent:claude", f"labels {lab}", apply)

    def test_a_gone_run_whose_issue_carries_the_outcome_is_settled_done_with_a_comment(self):
        n, _run = self.gone_run_entry()
        self.write_label_as_an_old_client(n, "in-review")
        out = api.queue(self.ctx, project=self.P)
        self.assertEqual(out["entries"][0]["state"], "done")
        self.assertEqual([s["evidence"] for s in out["settled"]], ["in-review"])
        thread = api.comments(self.ctx, project=self.P, n=n)["comments"]
        self.assertEqual(len(thread), 1)
        self.assertIn("`in-review`", thread[0]["body"])
        self.assertIn("settled done", thread[0]["body"])
        # settled once: the next read writes nothing
        before = self.branch_commits()
        self.assertNotIn("settled", api.queue(self.ctx, project=self.P))
        self.assertEqual(self.branch_commits(), before)

    def test_a_later_label_is_evidence_too(self):
        n, _run = self.gone_run_entry()
        self.write_label_as_an_old_client(n, "approved")
        self.assertEqual(api.resume(self.ctx, project=self.P)["settled"][0]["evidence"], "approved")

    def test_a_gone_run_without_an_outcome_is_stopped_without_completing(self):
        n, _run = self.gone_run_entry()
        before = self.branch_commits()
        entry = api.queue(self.ctx, project=self.P)["entries"][0]
        self.assertEqual(entry["state"], "in-progress")
        self.assertTrue(entry["stopped_without_completing"])
        self.assertEqual(self.branch_commits(), before)

    def test_a_live_run_is_never_settled(self):
        n = self.ready()
        run = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="human:brian")["run"]
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        self.write_label_as_an_old_client(n, "in-review")
        entry = api.queue(self.ctx, project=self.P)["entries"][0]
        self.assertEqual(entry["state"], "in-progress")
        self.assertFalse(entry["stopped_without_completing"])

    def test_a_label_that_predates_the_entry_is_not_evidence(self):
        n = self.feature()["created"]["id"]            # under-review: an outcome of review
        api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="human:brian",
                    run=wq.new_run_id(api.now(), pid=dead_pid()))
        entry = api.queue(self.ctx, project=self.P)["entries"][0]
        self.assertEqual(entry["state"], "waiting")
        self.assertTrue(entry["stopped_without_completing"])


class CommitBase(LocalBase):
    def commit(self, message: str, when: int) -> str:
        """A commit on the code branch, at a fixed time so 'newest' is well defined."""
        (self.proj / "README.md").write_text(f"code {when}\n")
        git(self.proj, "add", "README.md")
        stamp = f"@{when} +0000"
        subprocess.run(["git", "commit", "-q", "-m", message], cwd=self.proj, check=True,
                       env={**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp})
        return git(self.proj, "rev-parse", "HEAD")

    def indicator(self, n):
        return api.show(self.ctx, project=self.P, n=n)["commit_indicator"]


class TestCommitIndicator(CommitBase):
    """R-ISSUE-029: derived from git and the issue's links, never stored."""

    def test_two_commits_citing_the_number_show_two_and_the_newer_sha(self):
        n = self.feature()["created"]["id"]
        self.commit(f"First part (#{n})", 1_700_000_000)
        newer = self.commit(f"Second part, fixes #{n}", 1_700_000_100)
        ind = self.indicator(n)
        self.assertEqual(ind["count"], 2)
        self.assertEqual(ind["newest"], newer[:7])
        self.assertEqual(ind["text"], f"2 commits · {newer[:7]}")

    def test_no_commits_and_the_issues_branch_never_counts(self):
        n = self.feature()["created"]["id"]           # its own "issue #1: created" commit
        api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="agent:claude")
        self.assertEqual(self.indicator(n)["text"], "no commits")

    def test_other_numbers_and_other_projects_issues_do_not_count(self):
        n = self.feature()["created"]["id"]
        self.commit(f"Unrelated (#{n}0)", 1_700_000_000)
        self.commit(f"Filed as SpecItOut-Specification#{n}", 1_700_000_050)
        self.assertEqual(self.indicator(n)["count"], 0)
        self.commit(f"Demo#{n}: own project's name", 1_700_000_100)
        self.assertEqual(self.indicator(n)["count"], 1)

    def test_implemented_by_links_count_and_are_not_counted_twice(self):
        silent = self.commit("A commit that cites nothing", 1_700_000_000)
        n = self.feature(links=[{"rel": "implemented-by", "target": silent[:8]}])["created"]["id"]
        self.assertEqual(self.indicator(n)["count"], 1)
        cited = self.commit(f"Also cites it (#{n})", 1_700_000_100)
        n2 = self.feature("Second", links=[{"rel": "implemented-by", "target": cited}])["created"]["id"]
        self.commit(f"Third (#{n2})", 1_700_000_000 - 50)
        ind = self.indicator(n2)
        self.assertEqual(ind["count"], 2)
        self.assertEqual(ind["newest"], cited[:7])

    def test_relabelling_never_changes_the_indicator(self):
        n = self.feature()["created"]["id"]
        self.commit(f"Work (#{n})", 1_700_000_000)
        before = self.indicator(n)
        api.label(self.ctx, project=self.P, n=n, set_label="in-review", actor="agent:claude")
        self.assertEqual(self.indicator(n), before)
        self.assertNotIn("commit", (self.wt() / "issue-00001.md").read_text().split("---")[1])


class TestQueueCheck(CommitBase):
    def at(self, title, lifecycle, commit=False, comment=None):
        n = self.feature(title)["created"]["id"]
        if comment:
            api.comment(self.ctx, project=self.P, n=n, body=comment, actor="agent:claude")
        if lifecycle == "approved":   # set only from in-review in an implementation project
            api.label(self.ctx, project=self.P, n=n, set_label="in-review", actor="human:brian")
        if lifecycle != "under-review":
            api.label(self.ctx, project=self.P, n=n, set_label=lifecycle, actor="human:brian")
        if commit:
            self.commit(f"{title} (#{n})", 1_700_000_000 + n)
        return n

    def test_the_three_rules(self):
        ready_committed = self.at("Ready with a commit", "ready", commit=True)
        approved_bare = self.at("Approved, nothing committed", "approved")
        self.at("Approved with evidence", "approved", comment="Verified: the check passes and fails on revert.")
        review_bare = self.at("In review, nothing committed", "in-review")
        self.at("In review, uncommitted", "in-review", comment="The change is uncommitted, in the working tree.")
        self.at("Ready, nothing committed", "ready")
        self.at("In review with a commit", "in-review", commit=True)
        out = api.queue_check(self.ctx, project=self.P)
        self.assertEqual(out["checked"], 7)
        self.assertEqual(sorted(i["id"] for i in out["flagged"]), sorted([ready_committed, approved_bare,
                                                                           review_bare]))
        # a check reads; it never changes a label
        self.assertEqual(api.show(self.ctx, project=self.P, n=ready_committed)["lifecycle"], "ready")
        contradicting = api.queue_check(self.ctx, project=self.P, indicator="contradicting")["issues"]
        self.assertEqual([i["id"] for i in contradicting], [i["id"] for i in out["flagged"]])
        with_commits = api.queue_check(self.ctx, project=self.P, indicator="with-commits")["issues"]
        self.assertEqual(len(with_commits), 2)
        self.assertEqual(len(api.queue_check(self.ctx, project=self.P, indicator="without-commits")["issues"]), 5)

    def test_the_cli_check(self):
        n = self.at("Ready with a commit", "ready", commit=True)
        code, out = run_cli("issues", "queue", "--check", "--project", self.P)
        self.assertEqual(code, 0, out)
        self.assertEqual([i["id"] for i in out["flagged"]], [n])
        self.assertIn("1 commit · ", out["flagged"][0]["contradiction"])


GUIDE_V1 = """---
title: Guide
---

# Guide

Intro.

## Install

Run the installer.

### Options

`--prefix` sets the location.

```bash
# not a heading
```

## Use

Open the app.
"""


def docs_anchor(commit: str, **kw) -> dict:
    return {"page": "guide.md", "heading-path": ["Guide", "Install"], "block": {"type": "paragraph", "index": 0},
            "quote": "Run the installer.", "docs-commit": commit, **kw}


class TestDocsPage(LocalBase):
    """R-DOC-012: one section of one page, from the docs branch, without a checkout."""

    def setUp(self):
        super().setUp()
        git(self.proj, "checkout", "-q", "--orphan", "docs")
        git(self.proj, "rm", "-rq", "--cached", ".")
        (self.proj / "docs").mkdir()
        (self.proj / "docs" / "guide.md").write_text(GUIDE_V1)
        git(self.proj, "add", "docs/guide.md")
        git(self.proj, "commit", "-q", "-m", "docs v1")
        self.v1 = git(self.proj, "rev-parse", "HEAD")
        (self.proj / "docs" / "guide.md").write_text(GUIDE_V1.replace("Run the installer.", "Run install.sh."))
        git(self.proj, "commit", "-qam", "docs v2")
        self.v2 = git(self.proj, "rev-parse", "HEAD")
        git(self.proj, "checkout", "-qf", "main")
        git(self.proj, "clean", "-qfd")

    def test_a_section_from_the_docs_branch_whatever_is_checked_out(self):
        self.assertFalse((self.proj / "docs").exists())   # main is checked out
        code, out = run_cli("docs", "page", "guide.md", "--section", "Install", "--project", self.P)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["docs_commit"], self.v2)
        self.assertTrue(out["content"].startswith("## Install\n"))
        self.assertIn("Run install.sh.", out["content"])
        self.assertIn("### Options", out["content"])          # a subsection belongs to it
        self.assertNotIn("## Use", out["content"])            # the next section does not
        self.assertNotIn("Intro.", out["content"])
        self.assertEqual(out["title"], "Guide")

    def test_ref_returns_the_text_as_it_was(self):
        code, out = run_cli("docs", "page", "guide.md", "--section", "install", "--ref", self.v1[:7],
                            "--project", self.P)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["docs_commit"], self.v1)
        self.assertIn("Run the installer.", out["content"])

    def test_a_heading_inside_code_is_not_a_section(self):
        code, out = run_cli("docs", "page", "guide.md", "--section", "not a heading", "--project", self.P)
        self.assertEqual(code, 1)
        self.assertIn("no section", out["error"])

    def test_unknown_page_ref_or_branch_is_an_error(self):
        self.assertEqual(run_cli("docs", "page", "missing.md", "--project", self.P)[0], 1)
        self.assertEqual(run_cli("docs", "page", "guide.md", "--ref", "0000000", "--project", self.P)[0], 1)
        self.assertEqual(run_cli("docs", "page", "../README.md", "--project", self.P)[0], 1)
        git(self.proj, "branch", "-D", "docs")
        code, out = run_cli("docs", "page", "guide.md", "--project", self.P)
        self.assertEqual(code, 1)
        self.assertIn("no 'docs' branch", out["error"])

    def test_an_implementation_site_anchor_records_docs_commit_and_no_spec_version(self):
        out = self.feature(anchor=docs_anchor(self.v2))["created"]
        self.assertEqual(out["anchor"]["docs-commit"], self.v2)
        self.assertNotIn("spec-version", out["anchor"])
        self.assertIsNone(api.show(self.ctx, project=self.P, n=out["id"])["spec_version"])
        with self.assertRaises(IssueError):
            self.feature(anchor=docs_anchor("not-a-sha"))
        with self.assertRaises(IssueError):
            self.feature(anchor=docs_anchor(self.v2, **{"spec-version": "1.24.0"}))


class TestNotesOnImplementationSites(LocalBase):
    """R-DOC-010: notes on an implementation site, stored on that project's issues branch,
    promotable to a bug."""

    def add(self, body="The install step is out of date."):
        return api.notes_add(self.ctx, project=self.P, page="guide.md", anchor=docs_anchor("abc1234"),
                             body=body, actor="human:brian")

    def test_adding_a_note_creates_exactly_one_new_file_under_notes(self):
        self.add("first")
        before = git(self.proj, "rev-parse", "issues")
        out = self.add("second")
        changed = git(self.proj, "diff", "--name-status", before, "issues").splitlines()
        self.assertEqual(changed, [f"A\t{out['file']}"])
        self.assertEqual(api.notes_list(self.ctx, project=self.P, page="guide.md")["count"], 2)

    def test_an_agent_cannot_edit_a_note(self):
        self.add()
        with self.assertRaises(IssueError):
            api.notes_edit(self.ctx, project=self.P, n=1, body="changed", actor="agent:claude")

    def test_promoting_a_note_files_a_bug_with_its_anchor_linked_both_ways(self):
        self.add()
        code, out = run_cli("notes", "promote", "1", "--type", "bug", "--title", "Install step is wrong",
                            "--project", self.P, "--actor", "human:brian")
        self.assertEqual(code, 0, out)
        issue = api.show(self.ctx, project=self.P, n=out["issue"]["id"])
        self.assertEqual(issue["type"], "bug")
        self.assertEqual(issue["anchor"], docs_anchor("abc1234"))
        self.assertIn({"rel": "promoted-from", "target": "note:1"}, issue["links"])
        self.assertEqual(out["note"]["promoted_to"], issue["id"])

    def test_a_spec_type_is_refused_on_an_implementation_site(self):
        self.add()
        with self.assertRaises(IssueError) as err:
            api.notes_promote(self.ctx, project=self.P, n=1, issue_type="requirement", title="x",
                              actor="human:brian")
        self.assertIn("bug", str(err.exception))


class TestSpecProjectRefusesDocsAnchors(LocalBase):
    KIND = "specification"

    def test_a_docs_commit_anchor_is_refused_in_a_specification_project(self):
        with self.assertRaises(IssueError) as err:
            api.create(self.ctx, project=self.P, title="Typo", issue_type="correction",
                       anchor=docs_anchor("abc1234"), actor="human:brian")
        self.assertIn("implementation site", str(err.exception))

    def test_a_note_is_not_promoted_to_a_bug_in_a_specification_project(self):
        api.notes_add(self.ctx, project=self.P, page="guide.md",
                      anchor={**{k: v for k, v in docs_anchor("x").items() if k != "docs-commit"},
                              "spec-version": "1.24.0"}, body="note", actor="human:brian")
        with self.assertRaises(IssueError):
            api.notes_promote(self.ctx, project=self.P, n=1, issue_type="bug", title="x", actor="human:brian")


if __name__ == "__main__":
    unittest.main()
