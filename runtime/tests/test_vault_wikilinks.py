"""Wikilink extraction must not treat code as links.
Metal/C++ attributes ([[stage_in]], [[nodiscard]]) share wikilink syntax exactly."""

import unittest

import _vgutil  # noqa: F401
from specitout.vault.frontmatter import extract_wikilinks

CASES = [
    ("plain fence", "text\n```\n[[stage_in]]\n```\n", []),
    ("fence with a language tag", "text\n```metal\nvertex out v(uint i [[vertex_id]]) {}\n```\n", []),
    ("fence with four backticks", "text\n````\n[[nodiscard]]\n````\n", []),
    ("tilde fence", "text\n~~~cpp\n[[nodiscard]] int f();\n~~~\n", []),
    ("indented code block", "text\n\n    [[thread_position_in_grid]]\n\n", []),
    ("unclosed fence runs to EOF", "text\n```metal\n[[buffer(0)]]\nmore [[alsoCode]]\n", []),
    ("inline code span", "use `[[nodiscard]]` here\n", []),
    ("fence closed by a longer marker", "a\n```\n[[x]]\n`````\n", []),
    ("prose link", "see [[RealNote]] here\n", ["RealNote"]),
    ("prose between two fences", "```c\n[[a]]\n```\nprose [[RealLink]]\n```c\n[[b]]\n```\n", ["RealLink"]),
    ("alias form", "see [[note|Alias]]\n", ["note"]),
    ("embed form", "![[diagram]]\n", ["diagram"]),
    ("heading anchor stripped", "[[note#Section]]\n", ["note"]),
    ("link in an indented list continuation", "- item\n\n    continued [[StillALink]]\n", ["StillALink"]),
]


class WikilinkTests(unittest.TestCase):
    def test_cases(self):
        for label, body, want in CASES:
            with self.subTest(label):
                self.assertEqual([l["target"] for l in extract_wikilinks(body)], want)


if __name__ == "__main__":
    unittest.main()
