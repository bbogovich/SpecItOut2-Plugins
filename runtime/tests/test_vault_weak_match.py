"""R-VAULT-014.C4, C12 and R-VAULT-002.C13 (#38): the weak-match signal.

C4: an all-terms full-text match is weak too when the best chunk similarity is below the weak-match level
("OS/2 Warp 4 Workplace Shell" matched every term at 0.33 and was absent, VP-3). C12: the weak-match level
is chosen on a labelled baseline set by calibrate_thresholds.py --baseline (max Youden's J, absent positive);
the chooser is tested here, the level itself by the replay report on #38.
R-VAULT-002.C13: the policies state no numeric level and name `sio-vault vectors status`."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "eval"))

from vaultfixture import VaultFixture, note  # noqa: E402

LEVELS = {"floor": 0.245, "weak": 0.397, "source": {"floor": "test", "weak": "test"}}
REPO = HERE.parent.parent


class WeakAllTermsTests(VaultFixture):
    FILES = {
        "Areas/os2.md": note("OS/2 Warp desktop", "The Workplace Shell of OS/2 Warp 4 replaced the desktop."),
        "Areas/gui.md": note("GUI history", "Desktop environments from 1993 to 2007."),
    }

    def seeds(self, term, vec, **opts):
        from specitout.vault import query_context as qc
        with mock.patch.object(qc, "_vector_list", return_value=(vec, "hybrid: stub vectors")), \
                mock.patch("specitout.vault.vectors.thresholds", return_value=LEVELS):
            return qc._hybrid_seeds(self.db(), term, {"_cfg": self.cfg, **opts}, 3)

    def test_c4_all_terms_match_below_the_level_is_weak(self):
        out, info = self.seeds("workplace shell", [("Areas/os2.md", (0.33, "")), ("Areas/gui.md", (0.30, ""))])
        self.assertEqual(out["match_mode"], "all terms")
        self.assertTrue(info.get("weak_match"))
        self.assertIn("covers every term", info["note"])

    def test_c4_all_terms_match_at_or_above_the_level_is_not_weak(self):
        out, info = self.seeds("workplace shell", [("Areas/os2.md", (0.62, "")), ("Areas/gui.md", (0.30, ""))])
        self.assertEqual(out["match_mode"], "all terms")
        self.assertFalse(info.get("weak_match"))


class ChooseLevelTests(unittest.TestCase):
    """C12: the level calibrate_thresholds.py --baseline chooses."""

    def test_level_maximises_youden_j_absent_positive(self):
        from calibrate_thresholds import choose_level
        pairs = [("absent", 0.30), ("absent", 0.34), ("absent", 0.50), ("useful", 0.36), ("useful", 0.55)]
        best = choose_level(pairs)
        # Below 0.341 both absent low scores and no useful one are flagged: J = 2/3.
        self.assertEqual(best["level"], 0.341)
        self.assertEqual((best["absent_flagged"], best["useful_flagged"]), (2, 0))
        self.assertEqual((best["precision"], best["recall"]), (1.0, 0.667))

    def test_lowest_level_on_a_tie(self):
        from calibrate_thresholds import choose_level
        best = choose_level([("absent", 0.9), ("useful", 0.95)])
        self.assertEqual(best["youden_j"], 0.0)
        self.assertEqual(best["level"], 0.2)


class PolicyLevelTests(unittest.TestCase):
    """R-VAULT-002.C13: no numeric weak-match level in the policies; they name `vectors status`."""

    def test_policies_state_no_level_and_name_vectors_status(self):
        for name in ("vault-retrieval.md", "vault-capture.md"):
            text = (REPO / "SIO-Vault" / "policies" / name).read_text(encoding="utf-8")
            for line in text.splitlines():
                if re.search(r"weak", line, re.I):
                    self.assertIsNone(re.search(r"\b0\.\d+", line), f"{name}: {line}")
            self.assertIn("sio-vault vectors status", text, name)


if __name__ == "__main__":
    unittest.main()
