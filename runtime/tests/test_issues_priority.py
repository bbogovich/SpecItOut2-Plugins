"""Spec 1.9.0 issue-client rules: priority, dependencies, and the state an issue starts in.

Every issue starts `triage`, whoever files it (R-ISSUE-008 C3); `under-review` stays a valid label
for the issues that carry it.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_local import LocalBase  # noqa: E402

from specitout.issues import api  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


class TestStartState(LocalBase):
    def test_agent_filed_issue_starts_in_triage_like_any_other(self):
        out = self.feature(actor="agent:claude")
        self.assertEqual(out["created"]["lifecycle"], "triage")

    def test_create_stores_the_milestone(self):        # R-ISSUE-008 C12
        self.feature(milestone="Stage 1")
        self.assertIn("milestone: Stage 1", (self.wt() / "issue-00001.md").read_text())
        self.feature()
        self.assertNotIn("milestone: Stage", (self.wt() / "issue-00002.md").read_text())

    def test_human_filed_issue_starts_in_triage(self):
        out = self.feature(actor="human:brian")
        self.assertEqual(out["created"]["lifecycle"], "triage")

    def test_the_start_state_is_written_to_the_file_not_only_the_index(self):
        self.feature(actor="agent:claude")
        self.assertIn("labels: [triage]", (self.wt() / "issue-00001.md").read_text())

    def test_an_agent_files_a_well_defined_issue_at_ready(self):
        out = self.feature(labels=["ready"], actor="agent:claude", body="Do X. Done when Y.")
        self.assertEqual(out["created"]["lifecycle"], "ready")
        self.assertIn("labels: [ready]", (self.wt() / "issue-00001.md").read_text())

    def test_ready_at_creation_needs_a_body(self):
        with self.assertRaisesRegex(IssueError, "well-defined"):
            self.feature(labels=["ready"], actor="agent:claude", body="")

    def test_a_human_only_label_still_cannot_be_chosen_at_creation(self):
        with self.assertRaisesRegex(IssueError, "cannot be set at creation"):
            self.feature(labels=["approved"], actor="agent:claude")

    def test_under_review_is_reachable_in_an_implementation_project(self):
        self.feature(actor="human:brian")
        api.label(self.ctx, project=self.P, n=1, set_label="under-review", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["lifecycle"], "under-review")


class TestPriority(LocalBase):
    def test_priority_is_stored_listed_and_shown(self):
        self.feature(priority="critical")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["priority"], "critical")
        listed = api.list_issues(self.ctx, project=self.P)["issues"][0]
        self.assertEqual(listed["priority"], "critical")
        self.assertIn("priority: critical", (self.wt() / "issue-00001.md").read_text())

    def test_priority_defaults_to_unset(self):
        self.feature()
        self.assertIsNone(api.show(self.ctx, project=self.P, n=1)["priority"])

    def test_unknown_priority_is_refused_naming_the_scale(self):
        with self.assertRaisesRegex(IssueError, "unknown priority 'urgent'.*critical, high, medium, low"):
            self.feature(priority="urgent")

    def test_priority_can_be_edited_and_cleared(self):
        self.feature()
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["priority"], "high")
        api.edit(self.ctx, project=self.P, n=1, priority=None, actor="agent:claude")
        self.assertIsNone(api.show(self.ctx, project=self.P, n=1)["priority"])

    def test_an_edit_of_only_the_priority_is_not_nothing_to_edit(self):
        self.feature()
        api.edit(self.ctx, project=self.P, n=1, priority="low", actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["priority"], "low")

    def test_list_filters_by_priority(self):
        self.feature(title="a", priority="critical")
        self.feature(title="b", priority="low")
        out = api.list_issues(self.ctx, project=self.P, priority="critical")
        self.assertEqual([i["id"] for i in out["issues"]], [1])


class TestDependencies(LocalBase):
    def test_dependencies_are_normalised_to_project_and_id(self):
        self.feature(title="base")
        self.feature(title="dependent", depends_on=["1"])
        shown = api.show(self.ctx, project=self.P, n=2)
        self.assertEqual(shown["depends_on"], ["Demo#1"])

    def test_a_cross_project_dependency_is_kept_as_written(self):
        self.feature(depends_on=["SpecItOut-Specification#4"])
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["depends_on"],
                         ["SpecItOut-Specification#4"])

    def test_dependencies_are_listed_without_reading_issue_files(self):
        self.feature(title="base")
        self.feature(title="dependent", depends_on=["1"])
        listed = {i["id"]: i["depends_on"] for i in api.list_issues(self.ctx, project=self.P)["issues"]}
        self.assertEqual(listed[1], [])
        self.assertEqual(listed[2], ["Demo#1"])

    def test_an_issue_cannot_depend_on_itself(self):
        self.feature()
        with self.assertRaisesRegex(IssueError, "cannot depend on itself"):
            api.edit(self.ctx, project=self.P, n=1, depends_on=["1"], actor="agent:claude")

    def test_a_malformed_dependency_is_refused_with_the_expected_shape(self):
        with self.assertRaisesRegex(IssueError, "invalid dependency.*expected <id> or <project>#<id>"):
            self.feature(depends_on=["issue 4"])

    def test_dependencies_are_replaced_and_can_be_cleared_by_an_edit(self):
        self.feature(title="base")
        self.feature(title="second")
        self.feature(title="dependent", depends_on=["1"])
        api.edit(self.ctx, project=self.P, n=3, depends_on=["2"], actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=3)["depends_on"],
                         ["Demo#2"])
        api.edit(self.ctx, project=self.P, n=3, depends_on=[], actor="agent:claude")
        self.assertEqual(api.show(self.ctx, project=self.P, n=3)["depends_on"], [])

    def test_duplicate_dependencies_are_collapsed(self):
        self.feature(title="base")
        self.feature(title="dependent", depends_on=["1", "Demo#1"])
        self.assertEqual(api.show(self.ctx, project=self.P, n=2)["depends_on"],
                         ["Demo#1"])


if __name__ == "__main__":
    unittest.main()
