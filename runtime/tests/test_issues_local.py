"""Local issue backend — the source-of-truth path, tested against throwaway git repos only.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PY_ROOT))

from specitout.config import load_config  # noqa: E402
from specitout.issues import api  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class LocalBase(unittest.TestCase):
    KIND = "implementation"
    LABELS = [{"name": "ui", "description": "The interface"}, {"name": "docs", "description": "Docs"}]

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sio-test-"))
        self.proj = self.tmp / "proj"
        self.proj.mkdir()
        git(self.proj, "init", "-q", "-b", "main")
        git(self.proj, "config", "user.email", "t@example.com")
        git(self.proj, "config", "user.name", "Test")
        (self.proj / ".specitout").mkdir()
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(
            {"forge": "none", "project": "Demo", "kind": self.KIND, "labels": self.LABELS}))
        (self.proj / "README.md").write_text("code\n")
        git(self.proj, "add", "-A")
        git(self.proj, "commit", "-q", "-m", "init")
        self.cfg_path = self.tmp / "cfg.json"
        self.cfg_path.write_text(json.dumps({"issues": {
            "db": str(self.tmp / "state" / "issues.sqlite"),
            "worktrees": str(self.tmp / "state" / "worktrees")}}))
        self.ws_path = self.tmp / "workspaces.json"
        self.ws_path.write_text(json.dumps({"version": 1, "workspaces": [{
            "id": "WS-1", "name": "DemoSpace",
            "specification": {"path": str(self.proj)}, "implementations": [{"path": str(self.proj)}]}]}))
        self.env = {k: os.environ.get(k) for k in ("VG_CONFIG", "SPECITOUT_LOCK_TIMEOUT", "SPECITOUT_ACTOR")}
        os.environ["VG_CONFIG"] = str(self.cfg_path)
        os.environ.pop("SPECITOUT_ACTOR", None)
        self.ctx = self.new_ctx()
        self.P = str(self.proj)

    def tearDown(self):
        self.ctx.close()
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def new_ctx(self):
        return api.Context(load_config(), workspaces_path=self.ws_path)

    # helpers
    def wt(self) -> Path:
        return self.ctx.store(self.ctx.project(self.P)).dir

    def branch_commits(self) -> int:
        return int(git(self.proj, "rev-list", "--count", "issues"))

    def snapshot(self) -> dict:
        return {f.name: hashlib.sha1(f.read_bytes()).hexdigest() for f in self.wt().glob("*.md")}

    def feature(self, title="Add re-run", actor="agent:claude", **kw):
        return api.create(self.ctx, project=self.P, title=title, issue_type="feature",
                          spec_refs=kw.pop("spec_refs", ["app/monitoring.md#r-mon-003"]), actor=actor, **kw)


class TestCreateAndFormat(LocalBase):
    def test_create_writes_issue_file_on_orphan_branch(self):
        out = self.feature(body="The re-run is missing.")
        self.assertEqual(out["created"]["id"], 1)
        self.assertEqual(out["created"]["lifecycle"], "under-review")
        text = (self.wt() / "issue-00001.md").read_text()
        for field in ("id: 1", "type: feature", "state: open", "labels: [under-review]",
                      "created-by: agent:claude", "modified-by: [agent:claude]", "  - app/monitoring.md#r-mon-003"):
            self.assertIn(field, text)
        self.assertIn("The re-run is missing.", text)
        # orphan: no shared history with the code branch
        r = subprocess.run(["git", "merge-base", "main", "issues"], cwd=self.proj, capture_output=True)
        self.assertNotEqual(r.returncode, 0, "issues branch must share no history with main")

    def test_worktree_is_outside_project_and_checkout_untouched(self):
        self.feature()
        self.assertNotIn(str(self.proj), str(self.wt()))
        self.assertEqual(git(self.proj, "status", "--porcelain"), "")
        self.assertEqual(git(self.proj, "rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertFalse((self.proj / "issues").exists())

    def test_titles_with_yaml_special_characters_round_trip(self):
        title = 'Colon: "quotes", #hash and [brackets]'
        self.feature(title=title)
        self.assertEqual(api.show(self.new_ctx(), project=self.P, n=1)["title"], title)

    def test_ids_increment_and_are_five_digit_padded(self):
        for i in range(3):
            self.feature(title=f"t{i}")
        self.assertEqual(sorted(f.name for f in self.wt().glob("issue-?????.md")),
                         ["issue-00001.md", "issue-00002.md", "issue-00003.md"])


class TestEnforcement(LocalBase):
    def to_in_review(self, n=1):
        # 1.22.0: in an implementation project `approved` is set only from `in-review`.
        for lab in ("ready", "in-progress", "in-review"):
            api.label(self.ctx, project=self.P, n=n, set_label=lab, actor="agent:claude")

    def test_agent_cannot_approve_human_can(self):
        self.feature()
        self.to_in_review()
        with self.assertRaisesRegex(IssueError, "only be applied by a human"):
            api.label(self.ctx, project=self.P, n=1, set_label="approved", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "in-review")
        api.label(self.ctx, project=self.P, n=1, set_label="approved", actor="human:brian")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "approved")

    def test_implementation_issue_requires_spec_ref(self):
        for t in ("feature", "test", "spec-sync"):
            with self.assertRaisesRegex(IssueError, "must cite the spec"):
                api.create(self.ctx, project=self.P, title="x", issue_type=t, actor="human:brian")

    # R-ISSUE-008 (spec 1.2.0): a reporter may file a bug without knowing which
    # requirement it violates; the reviewer must identify it during diagnosis.
    def test_bug_may_be_filed_without_spec_ref(self):
        out = api.create(self.ctx, project=self.P, title="Crash on open", issue_type="bug",
                         body="It crashes.", actor="human:brian")
        self.assertEqual(out["created"]["type"], "bug")

    def test_bug_cannot_pass_diagnosis_without_spec_ref(self):
        api.create(self.ctx, project=self.P, title="Crash", issue_type="bug", actor="human:brian")
        api.comment(self.ctx, project=self.P, n=1, body="Cause found.", actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "no spec references"):
            api.label(self.ctx, project=self.P, n=1, set_label="diagnosed", actor="agent:claude")

    def test_bug_cannot_pass_diagnosis_without_analysis_comment(self):
        api.create(self.ctx, project=self.P, title="Crash", issue_type="bug", actor="human:brian")
        api.edit(self.ctx, project=self.P, n=1, spec_refs=["app/app-shell.md#r-app-004"], actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "no analysis comment"):
            api.label(self.ctx, project=self.P, n=1, set_label="diagnosed", actor="agent:claude")

    def test_bug_diagnosis_with_refs_and_analysis(self):
        api.create(self.ctx, project=self.P, title="Crash", issue_type="bug", actor="human:brian")
        api.comment(self.ctx, project=self.P, n=1, actor="agent:claude",
                    body="Cause: missing vault path. Violates R-APP-004. Proposed fix: degrade visibly.")
        api.edit(self.ctx, project=self.P, n=1, spec_refs=["app/app-shell.md#r-app-004"],
                 spec_version="1.2.0", actor="agent:claude")
        api.label(self.ctx, project=self.P, n=1, set_label="diagnosed", actor="agent:claude")
        shown = api.show(self.ctx, project=self.P, n=1)
        self.assertIn("diagnosed", shown["labels"])
        self.assertEqual(shown["spec-refs"] if "spec-refs" in shown else shown.get("spec_refs"),
                         ["app/app-shell.md#r-app-004"])

    def test_agent_may_set_spec_refs_but_not_body(self):
        api.create(self.ctx, project=self.P, title="Crash", issue_type="bug", body="orig", actor="human:brian")
        api.edit(self.ctx, project=self.P, n=1, spec_refs=["app/x.md"], actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "may not rewrite an issue body"):
            api.edit(self.ctx, project=self.P, n=1, body="replaced", actor="agent:claude")

    def test_exactly_one_lifecycle_label(self):
        self.feature()
        api.label(self.ctx, project=self.P, n=1, add=["ui"], actor="agent:claude")
        api.label(self.ctx, project=self.P, n=1, set_label="ready", actor="agent:claude")
        api.label(self.ctx, project=self.P, n=1, set_label="in-progress", actor="agent:claude")
        labels = api.show(self.ctx, project=self.P, n=1)["labels"]
        self.assertEqual(labels, ["in-progress", "ui"])

    def test_lifecycle_label_cannot_be_added_as_topical_or_set_at_creation(self):
        self.feature()
        with self.assertRaisesRegex(IssueError, "lifecycle label"):
            api.label(self.ctx, project=self.P, n=1, add=["ready"], actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "cannot be set at creation"):
            self.feature(labels=["approved"])

    def test_repository_specific_labels_are_checked_against_type(self):
        self.feature()
        with self.assertRaisesRegex(IssueError, "not a lifecycle label of an implementation project"):
            api.label(self.ctx, project=self.P, n=1, set_label="applied", actor="human:brian")

    def test_agent_cannot_reach_verified_without_approval(self):
        self.feature()
        with self.assertRaisesRegex(IssueError, "after a human has set 'approved'"):
            api.label(self.ctx, project=self.P, n=1, set_label="verified", actor="agent:claude")
        self.to_in_review()
        api.label(self.ctx, project=self.P, n=1, set_label="approved", actor="human:brian")
        api.label(self.ctx, project=self.P, n=1, set_label="verified", actor="agent:claude")

    def test_agent_cannot_rewrite_body_human_can(self):
        self.feature(body="original")
        with self.assertRaisesRegex(IssueError, "may not rewrite an issue body"):
            api.edit(self.ctx, project=self.P, n=1, body="replaced", actor="agent:claude")
        api.edit(self.ctx, project=self.P, n=1, body="typo fixed", actor="human:brian")
        full = api.show(self.ctx, project=self.P, n=1, full=True)
        self.assertIn("typo fixed", full["body"])
        self.assertEqual(full["modified_by"], ["agent:claude", "human:brian"])

    def test_agents_never_edit_comments_humans_edit_recorded(self):
        self.feature()
        api.comment(self.ctx, project=self.P, n=1, body="first", actor="agent:claude")
        with self.assertRaisesRegex(IssueError, "never edit existing comments"):
            api.edit_comment(self.ctx, project=self.P, n=1, c=1, body="x", actor="agent:claude")
        api.edit_comment(self.ctx, project=self.P, n=1, c=1, body="fixed slip", actor="human:brian")
        thread = api.comments(self.ctx, project=self.P, n=1)["comments"]
        self.assertEqual(thread[0]["modified_by"], ["agent:claude", "human:brian"])

    def test_writes_require_a_valid_actor(self):
        with self.assertRaisesRegex(IssueError, "requires an actor"):
            self.feature(actor=None)
        with self.assertRaisesRegex(IssueError, "invalid actor"):
            self.feature(actor="claude")


class TestHistoryAndCommits(LocalBase):
    def test_one_commit_per_mutation(self):
        self.wt()   # creates the orphan branch (one bootstrap commit, not a mutation)
        base = self.branch_commits()
        self.feature()
        self.assertEqual(self.branch_commits(), base + 1)
        api.comment(self.ctx, project=self.P, n=1, body="c", actor="agent:claude")
        self.assertEqual(self.branch_commits(), base + 2)
        api.label(self.ctx, project=self.P, n=1, set_label="ready", actor="agent:claude")
        self.assertEqual(self.branch_commits(), base + 3)
        api.close(self.ctx, project=self.P, n=1, reason="completed", actor="human:brian")
        self.assertEqual(self.branch_commits(), base + 4)
        msg = git(self.proj, "log", "-1", "--format=%B", "issues")
        self.assertIn("Actor: human:brian", msg)

    def test_adding_a_comment_creates_exactly_one_file_and_modifies_none(self):
        self.feature()
        api.comment(self.ctx, project=self.P, n=1, body="one", actor="agent:claude")
        before = self.snapshot()
        api.comment(self.ctx, project=self.P, n=1, body="two", actor="human:brian")
        after = self.snapshot()
        self.assertEqual(set(after) - set(before), {"issue-00001-02.md"})
        self.assertEqual({k: after[k] for k in before}, before, "no existing file may change")
        changed = git(self.proj, "show", "--name-status", "--format=", "issues").splitlines()
        self.assertEqual(changed, ["A\tissues/issue-00001-02.md"])

    def test_comment_numbering_is_numeric_past_99(self):
        self.feature()
        store = self.ctx.store(self.ctx.project(self.P))
        for c in range(1, 100):   # 1..99 written directly: this tests allocation, not 99 commits
            (store.dir / f"issue-00001-{c:02d}.md").write_text(
                f"---\nissue: 1\nid: {c}\ncreated: 2026-01-01T00:00:00Z\ncreated-by: human:x\n"
                f"modified: 2026-01-01T00:00:00Z\nmodified-by: [human:x]\n---\n\nc{c}\n")
        subprocess.run(["git", "add", "-A"], cwd=store.wt, check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=store.wt, check=True)
        out = api.comment(self.ctx, project=self.P, n=1, body="hundredth", actor="agent:claude")
        self.assertEqual(out["comment"], 100)
        self.assertEqual(out["file"], "issue-00001-100.md")
        api.comment(self.ctx, project=self.P, n=1, body="hundred-first", actor="agent:claude")
        self.assertEqual(store.comment_numbers(1)[-3:], [99, 100, 101])
        self.assertLess(sorted(p.name for p in store.dir.glob("issue-00001-*.md")).index("issue-00001-100.md"),
                        sorted(p.name for p in store.dir.glob("issue-00001-*.md")).index("issue-00001-11.md"),
                        "sanity: lexical order WOULD put 100 before 11 — which is why we never use it")
        thread = api.comments(self.new_ctx(), project=self.P, n=1)["comments"]
        self.assertEqual([t["id"] for t in thread][-3:], [99, 100, 101])
        self.assertEqual(thread[-2]["body"].strip(), "hundredth")

    def test_unknown_frontmatter_keys_survive_verbatim(self):
        self.feature()
        path = self.wt() / "issue-00001.md"
        text = path.read_text()
        extra = "future-field:\n  nested: {a: 1}\n  weird: [x, y]"
        path.write_text(text.replace("closed-by:\n---", f"closed-by:\n{extra}\n---"))
        git(self.wt().parent, "commit", "-qam", "add a field from a newer client")
        api.label(self.ctx, project=self.P, n=1, set_label="ready", actor="agent:claude")
        self.assertIn(extra, path.read_text())

    def test_close_and_reopen(self):
        self.feature()
        api.close(self.ctx, project=self.P, n=1, reason="not_planned", actor="human:brian")
        with self.assertRaisesRegex(IssueError, "already closed"):
            api.close(self.ctx, project=self.P, n=1, reason="completed", actor="human:brian")
        text = (self.wt() / "issue-00001.md").read_text()
        self.assertIn("state: closed", text)
        self.assertIn("state-reason: not_planned", text)
        self.assertIn("closed-by: human:brian", text)
        api.reopen(self.ctx, project=self.P, n=1, actor="human:brian")
        text = (self.wt() / "issue-00001.md").read_text()
        self.assertIn("state: open", text)
        self.assertIn("state-reason: reopened", text)


class TestLockAndIndex(LocalBase):
    def test_lock_contention_blocks_second_writer(self):
        self.feature()
        os.environ["SPECITOUT_LOCK_TIMEOUT"] = "0.3"
        store = self.ctx.store(self.ctx.project(self.P))
        fd = os.open(store.lock_path, os.O_RDWR | os.O_CREAT)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            before = self.branch_commits()
            with self.assertRaisesRegex(IssueError, "locked by another writer"):
                api.comment(self.ctx, project=self.P, n=1, body="blocked", actor="agent:claude")
            self.assertEqual(self.branch_commits(), before, "a blocked writer must not commit")
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        api.comment(self.ctx, project=self.P, n=1, body="now fine", actor="agent:claude")

    def _queries(self, ctx):
        q = lambda **kw: api.list_issues(ctx, project=self.P, **kw)  # noqa: E731
        return [q(state="all"), q(), q(label="ui"), q(issue_type="bug"), q(spec_ref="app/monitoring.md"),
                q(text="stemming"), api.show(ctx, project=self.P, n=2, full=True),
                api.comments(ctx, project=self.P, n=1)]

    def test_index_rebuild_reproduces_identical_results(self):
        self.feature()
        api.create(self.ctx, project=self.P, title="Crash", issue_type="bug",
                   spec_refs=["app/app-shell.md#r-app-004"], body="about stemming", actor="human:brian")
        api.comment(self.ctx, project=self.P, n=1, body="note", actor="agent:claude")
        api.label(self.ctx, project=self.P, n=1, add=["ui"], actor="agent:claude")
        api.close(self.ctx, project=self.P, n=2, reason="completed", actor="human:brian")
        before = self._queries(self.ctx)
        self.ctx.close()
        Path(load_config()["issues"]["db"]).unlink()
        self.ctx = self.new_ctx()
        api.sync(self.ctx, project=self.P, reindex_only=True)
        self.assertEqual(self._queries(self.ctx), before)

    def test_workspace_scope(self):
        self.feature()
        by_name = api.list_issues(self.ctx, workspace="DemoSpace")
        by_id = api.list_issues(self.ctx, workspace="WS-1")
        self.assertEqual(by_name["count"], 1)
        self.assertEqual(by_name, by_id)
        members = self.ctx.conn.execute("SELECT role FROM workspace_members ORDER BY role").fetchall()
        self.assertEqual([r["role"] for r in members], ["implementation", "specification"])
        with self.assertRaisesRegex(IssueError, "unknown workspace"):
            api.list_issues(self.ctx, workspace="Nope")

    def test_unconfigured_project_is_refused(self):
        (self.proj / ".specitout" / "sdd.json").unlink()
        with self.assertRaisesRegex(IssueError, "not configured"):
            self.feature()


class TestCliContract(LocalBase):
    def run_cli(self, *args, actor=None):
        env = {**os.environ, "PYTHONPATH": str(PY_ROOT)}
        if actor:
            env["SPECITOUT_ACTOR"] = actor
        r = subprocess.run([sys.executable, "-m", "specitout.sio", *args], cwd=self.proj,
                           capture_output=True, text=True, env=env)
        return r.returncode, json.loads(r.stdout), r.stderr

    def test_success_error_and_usage_are_all_json_on_stdout(self):
        code, out, _ = self.run_cli("issues", "create", "--title", "t", "--type", "feature",
                                    "--spec-ref", "app/x.md", actor="agent:claude")
        self.assertEqual(code, 0)
        self.assertEqual(out["created"]["id"], 1)
        code, out, _ = self.run_cli("issues", "label", "1", "--set", "approved", actor="agent:claude")
        self.assertEqual(code, 1)
        self.assertIn("error", out)
        code, out, _ = self.run_cli("issues", "show")
        self.assertEqual(code, 2)
        self.assertIn("usage", out["error"])

    def test_body_from_stdin(self):
        env = {**os.environ, "PYTHONPATH": str(PY_ROOT), "SPECITOUT_ACTOR": "human:brian"}
        r = subprocess.run([sys.executable, "-m", "specitout.sio", "issues", "create", "--title", "t",
                            "--type", "bug", "--body", "-"], cwd=self.proj, input="line1\nline2\n",
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("line1\nline2", api.show(self.new_ctx(), project=self.P, n=1, full=True)["body"])


if __name__ == "__main__":
    unittest.main()
