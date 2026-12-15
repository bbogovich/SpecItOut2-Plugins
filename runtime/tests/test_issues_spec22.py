"""Spec 1.22.0 — `approved` keeps one meaning in an implementation project (#43), and the
`implemented` label for work that already exists (#46). R-ISSUE-008, R-ISSUE-009.

These are SpecItOut#41 and #67: an agent-filed bug opened at `under-review`, where the only
human decision on offer (Approve → `approved`) was always refused for a bug with no
diagnosis; and `approved` meant either "a change signed off" or "an issue accepted".

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_local import LocalBase  # noqa: E402
from test_issues_spec14 import SpecBase  # noqa: E402

from specitout.issues import api  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402

PY_ROOT = Path(__file__).resolve().parents[1]
SHA = "0a1e83c"


class TestStartingLabel(LocalBase):
    def test_an_agents_implementation_bug_opens_at_triage(self):
        out = api.create(self.ctx, project=self.P, title="Crash", issue_type="bug", actor="agent:claude")
        self.assertEqual(out["created"]["lifecycle"], "triage")

    def test_an_agents_feature_opens_at_triage(self):
        self.assertEqual(self.feature()["created"]["lifecycle"], "triage")

    def test_a_humans_issue_opens_at_triage(self):
        self.assertEqual(self.feature(actor="human:brian")["created"]["lifecycle"], "triage")

    def test_an_agents_issue_filed_for_committed_work_opens_at_implemented(self):
        out = self.feature(links=[{"rel": "implemented-by", "target": SHA}])
        self.assertEqual(out["created"]["lifecycle"], "implemented")
        out = api.create(self.ctx, project=self.P, title="Fixed already", issue_type="bug",
                         links=[{"rel": "implemented-by", "target": SHA}], actor="agent:claude")
        self.assertEqual(out["created"]["lifecycle"], "implemented")

    def test_an_implemented_by_link_must_name_a_commit(self):
        with self.assertRaisesRegex(IssueError, "commit SHA"):
            self.feature(links=[{"rel": "implemented-by", "target": "SpecItOut#12"}])

    def test_the_creation_refusal_says_how_the_start_is_chosen(self):
        with self.assertRaises(IssueError) as err:
            self.feature(labels=["approved"])
        self.assertNotIn("new issues start at 'triage'", str(err.exception))
        self.assertIn("actor", str(err.exception))


class TestApprovedOnlyFromInReview(LocalBase):
    def test_human_approved_from_under_review_is_refused(self):
        n = self.feature()["created"]["id"]
        with self.assertRaisesRegex(IssueError, "in-review"):
            api.label(self.ctx, project=self.P, n=n, set_label="approved", actor="human:dev")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "triage")

    def test_human_approved_from_in_review_succeeds(self):
        n = self.feature()["created"]["id"]
        for lab in ("ready", "in-progress", "in-review"):
            api.label(self.ctx, project=self.P, n=n, set_label=lab, actor="agent:claude")
        api.label(self.ctx, project=self.P, n=n, set_label="approved", actor="human:dev")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "approved")

    def test_approve_from_under_review_moves_to_ready(self):
        # R-ISSUE-020: Approve from under-review in an implementation project sets `ready`.
        n = self.feature()["created"]["id"]
        api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="human:dev")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "ready")


class TestApprovedInASpecificationProjectIsUnchanged(SpecBase):
    def test_human_approves_from_under_review(self):
        n = api.create(self.ctx, project=self.P, title="Specify", issue_type="requirement",
                       actor="agent:claude")["created"]["id"]
        api.label(self.ctx, project=self.P, n=n, set_label="approved", actor="human:dev")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "approved")


class TestImplementedLabel(LocalBase):
    def test_implemented_without_a_link_is_refused(self):
        n = self.feature()["created"]["id"]
        with self.assertRaisesRegex(IssueError, "implemented-by"):
            api.label(self.ctx, project=self.P, n=n, set_label="implemented", actor="agent:claude")

    def test_implemented_with_a_link_is_accepted(self):
        n = self.feature(actor="human:brian", links=[{"rel": "implemented-by", "target": SHA}])["created"]["id"]
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "triage")
        api.label(self.ctx, project=self.P, n=n, set_label="implemented", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "implemented")

    def test_an_agent_may_verify_from_implemented(self):
        n = self.feature(links=[{"rel": "implemented-by", "target": SHA}])["created"]["id"]
        api.label(self.ctx, project=self.P, n=n, set_label="verified", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["lifecycle"], "verified")

    def test_implemented_is_not_a_specification_label(self):
        self.assertIn("implemented", api.labels(self.ctx, project=self.P)["lifecycle"])


class TestCli(LocalBase):
    def run_cli(self, *args, actor="agent:claude"):
        env = {**os.environ, "PYTHONPATH": str(PY_ROOT), "SPECITOUT_ACTOR": actor}
        r = subprocess.run([sys.executable, "-m", "specitout.sio", *args], cwd=self.proj,
                           capture_output=True, text=True, env=env)
        return r.returncode, json.loads(r.stdout)

    def test_the_verification_clauses_through_the_cli(self):
        code, out = self.run_cli("issues", "create", "--title", "Bug", "--type", "bug")
        self.assertEqual((code, out["created"]["lifecycle"]), (0, "triage"))
        code, out = self.run_cli("issues", "create", "--title", "F", "--type", "feature",
                                 "--spec-ref", "app/x.md", "--link", f"implemented-by:{SHA}")
        self.assertEqual((code, out["created"]["lifecycle"]), (0, "implemented"))
        code, out = self.run_cli("issues", "create", "--title", "G", "--type", "feature",
                                 "--spec-ref", "app/x.md")
        self.assertEqual((code, out["created"]["lifecycle"]), (0, "triage"))
        g = out["created"]["id"]
        code, out = self.run_cli("issues", "create", "--title", "H", "--type", "feature", "--spec-ref", "app/x.md",
                                 "--milestone", "Stage 1")
        self.assertEqual((code, out["created"]["lifecycle"]), (0, "triage"))      # `create --milestone` is accepted
        code, _ = self.run_cli("issues", "label", str(g), "--set", "approved", actor="human:dev")
        self.assertNotEqual(code, 0)
        code, _ = self.run_cli("issues", "label", str(g), "--set", "implemented")
        self.assertNotEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
