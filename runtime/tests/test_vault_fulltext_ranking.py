"""R-VAULT-007.C13, C14, C15 (#36): full-text ranking.

- C13: in the all-terms pass, a note whose title or a heading holds every term ranks ahead of one that
  holds them only in its body. FTS5's bm25 sums the weighted frequencies of all columns into one
  saturated term frequency over the whole row's length, so the column weights (C3) bought a long, titled
  note little against a short body match, and the confidence and type factors decided the order
  ("GUI history research" ranked a short memory note first).
- C14: of two body-only matches with the same term frequency, the shorter ranks first.
- C15: a short capitalised term (five characters or fewer) and a term with a digit are whole tokens, not
  prefixes; a dotted number matches only its sequence of tokens.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402
from specitout.vault.query import search  # noqa: E402

FILLER = " ".join(f"filler{i} sentence about unrelated matters." for i in range(400))


def paths(out):
    return [r["path"] for r in out.get("results", [])]


class TitleFirstTests(VaultFixture):
    FILES = {
        # A long research note titled with every term.
        "Inbox/gui-history-research-era-1.md": note(
            "GUI history research: era 1, 1963 to 1983",
            "## Sources\n\nThe Alto, the Star and the Lisa. " + FILLER * 3 + " Research continues."),
        # A short note that mentions the phrase only in its body, other factors equal.
        "Memory/pack-groups.md": note(
            "One order for the pack groups",
            "Ordering the packs; the GUI history research pages use the same order. GUI history research "
            "lists the packs, and the history research of each GUI follows it."),
        # Every term in a heading, none in the title.
        "Areas/timeline.md": note(
            "Timeline of desktops",
            "Intro.\n\n## GUI history research notes\n\n" + FILLER),
        "Areas/plain.md": note(
            "Plain note", "Some GUI words, a history and a research remark. " + FILLER),
    }

    def test_title_match_ranks_ahead_of_a_short_body_match(self):
        out = search(self.db(), "GUI history research", {})
        found = paths(out)
        self.assertIn(found[0], ("Inbox/gui-history-research-era-1.md", "Areas/timeline.md"), out)
        self.assertLess(found.index("Inbox/gui-history-research-era-1.md"), found.index("Memory/pack-groups.md"))

    def test_heading_match_ranks_ahead_of_a_body_match_other_factors_equal(self):
        found = paths(search(self.db(), "GUI history research", {}))
        self.assertLess(found.index("Areas/timeline.md"), found.index("Areas/plain.md"), found)


class LengthTests(VaultFixture):
    FILES = {
        "Areas/short.md": note("Alpha", "The flux capacitor needs calibration."),
        "Areas/long.md": note("Beta", "The flux capacitor needs calibration. " + FILLER),
    }

    def test_the_shorter_body_match_ranks_first(self):
        found = paths(search(self.db(), "flux capacitor calibration", {}))
        self.assertEqual(found[:2], ["Areas/short.md", "Areas/long.md"], found)


class WholeTokenTests(VaultFixture):
    FILES = {
        "Areas/openstep-42.md": note("OPENSTEP 4.2 for Mach", "OPENSTEP 4.2 shipped in 1997."),
        "Areas/openstep-4.md": note("OPENSTEP 4 notes", "OPENSTEP 4 and its successor."),
        "Areas/openstep-42x.md": note("OPENSTEP builds", "OPENSTEP 42x and OPENSTEP 4 25 builds."),
        "Areas/psion.md": note("Psion Series 3a", "A palmtop organiser."),
        "Areas/psionic.md": note("Psionic powers", "Fiction about psionics."),
    }

    def test_a_dotted_number_matches_only_its_sequence(self):
        found = paths(search(self.db(), "OPENSTEP 4.2", {}))
        self.assertIn("Areas/openstep-42.md", found)
        self.assertNotIn("Areas/openstep-4.md", found)
        self.assertNotIn("Areas/openstep-42x.md", found)

    def test_a_short_capitalised_term_is_not_a_prefix(self):
        found = paths(search(self.db(), "Psion", {}))
        self.assertIn("Areas/psion.md", found)
        self.assertNotIn("Areas/psionic.md", found)

    def test_a_lower_case_or_long_term_is_still_a_prefix(self):
        self.assertIn("Areas/psionic.md", paths(search(self.db(), "psion", {})))
        self.assertIn("Areas/psion.md", paths(search(self.db(), "Palmto", {})))


if __name__ == "__main__":
    unittest.main()
