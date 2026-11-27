"""Issue kinds per tier (R-ISSUE-009 extended, P66/P79): definition and design projects, and repositories
holding several tiers (`kind` a list), where each issue takes the kind of its type. Throwaway git repos only.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_issues_local import LocalBase  # noqa: E402

from specitout.issues import api  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


class Base(LocalBase):
    LABELS = []

    def make(self, t, actor="human:brian", **kw):
        return api.create(self.ctx, project=self.P, title=f"A {t}", issue_type=t, actor=actor, **kw)["created"]

    def lifecycle(self, n):
        return api.show(self.ctx, project=self.P, n=n)["lifecycle"]

    def approve_and_apply(self, n):
        api.label(self.ctx, project=self.P, n=n, set_label="approved", actor="human:brian")
        api.label(self.ctx, project=self.P, n=n, set_label="applied", actor="agent:claude")
        self.assertEqual(self.lifecycle(n), "applied")


class TestDefinition(Base):
    KIND = "definition"

    def test_definition_types_follow_the_document_lifecycle(self):
        for t in ("feature", "change-request", "correction", "clarification", "spike"):
            self.make(t)
        self.approve_and_apply(1)          # a definition feature is applied, not implemented
        with self.assertRaisesRegex(IssueError, "not a lifecycle label of a definition project"):
            api.label(self.ctx, project=self.P, n=2, set_label="in-progress", actor="human:brian")

    def test_specification_types_are_refused(self):
        with self.assertRaisesRegex(IssueError, "not an issue type of a definition project"):
            self.make("requirement")


class TestDesign(Base):
    KIND = "design"

    def test_design_issue(self):
        self.make("design", actor="agent:claude")
        self.assertEqual(self.lifecycle(1), "under-review")
        self.approve_and_apply(1)
        self.make("design-request")          # a design change no feature drives (P79 rev 2)
        with self.assertRaisesRegex(IssueError, "not an issue type of a design project"):
            self.make("feature")


class TestConsolidated(Base):
    KIND = ["definition", "design", "specification"]

    def test_every_document_tier_type(self):
        for t in ("feature", "design", "requirement", "architecture", "spike"):
            self.make(t)
        self.approve_and_apply(2)
        with self.assertRaisesRegex(IssueError, "definition \\+ design \\+ specification project"):
            self.make("spec-sync", spec_refs=["R-1"])


class TestStandalone(Base):
    KIND = ["definition", "design", "specification", "implementation"]

    def test_feature_is_the_implementations(self):
        with self.assertRaisesRegex(IssueError, "must cite the spec pages"):
            self.make("feature")
        self.make("feature", spec_refs=["R-1"])
        with self.assertRaisesRegex(IssueError, "specification-repository label"):
            api.label(self.ctx, project=self.P, n=1, set_label="applied", actor="human:brian")
        api.label(self.ctx, project=self.P, n=1, set_label="in-progress", actor="human:brian")

    def test_document_types_keep_their_lifecycle(self):
        self.make("change-request")
        self.approve_and_apply(1)
        self.make("bug", actor="agent:claude")
        self.assertEqual(self.lifecycle(2), "triage")


if __name__ == "__main__":
    unittest.main(verbosity=2)
