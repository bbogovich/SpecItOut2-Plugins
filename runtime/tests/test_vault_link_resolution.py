"""Wikilink resolution, especially relative targets."""

import unittest

import _vgutil  # noqa: F401
from specitout.vault.indexer import resolve_link

IDX = {
    "sio-plan": ["Projects/ScriptItOut/spec/sio-plan.md"],
    "sio-spec-index": ["Projects/ScriptItOut/spec/draft/sio-spec-index.md"],
    "other": ["Areas/other.md"],
}
CASES = [
    ("../sio-plan.md", "Projects/ScriptItOut/spec/draft/x.md", "Projects/ScriptItOut/spec/sio-plan.md", True),
    ("../sio-spec-index.md", "Projects/ScriptItOut/spec/draft/a/b.md", "Projects/ScriptItOut/spec/draft/sio-spec-index.md", True),
    ("./other.md", "Areas/x.md", "Areas/other.md", True),
    ("../nope.md", "Areas/x.md", "nope.md", False),
    ("other", "Areas/x.md", "Areas/other.md", True),
    ("../../../escape.md", "Areas/x.md", "../../../escape.md", False),  # escapes the root: reported
]


class LinkResolutionTests(unittest.TestCase):
    def test_cases(self):
        for target, src, want_path, want_exists in CASES:
            with self.subTest(target=target, src=src):
                r = resolve_link(target, src, IDX)
                self.assertEqual((r["path"], r["exists"]), (want_path, want_exists))


if __name__ == "__main__":
    unittest.main()
