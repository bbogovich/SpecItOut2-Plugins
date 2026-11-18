"""`vg proposals` with optional flags left out, as the Vault Analysis app sends them.

Absent CLI flags read as the JS-undefined sentinel (UNDEF). The ledger is written with
`json.dumps`, which cannot serialize it, so every optional flag must reach the ledger as None:
accepting a proposal without a note failed with "Object of type _Undefined is not JSON
serializable".
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402


class ProposalOptionalFlagTests(VaultFixture):
    FILES = {"Areas/a.md": note("A note", "Body.", keywords=["vault"])}

    def setUp(self):
        super().setUp()
        with open(self.config_path) as fh:
            settings = json.load(fh)
        settings["analysisDir"] = os.path.join(self.tmp, "analysis")
        with open(self.config_path, "w") as fh:
            json.dump(settings, fh)

    def vg(self, *args, **kw):
        # No actor, so `by` is also absent.
        env = {**(kw.pop("env", None) or {}), "SPECITOUT_ACTOR": ""}
        return super().vg(*args, env=env, **kw)

    def test_add_status_and_assess_without_optional_flags(self):
        added, _ = self.vg("proposals", "add", "--title", "Rank recent notes higher", "--proposal", "Boost recency.")
        pid = added["id"]
        updated, _ = self.vg("proposals", "status", pid, "--set", "accepted")
        self.assertEqual(updated["now"], "accepted")
        self.vg("proposals", "assess", "--summary", "one run")
        shown, _ = self.vg("proposals", "show", pid)
        self.assertEqual(shown["status"], "accepted")
        self.assertIsNone(shown["history"][-1]["note"])


if __name__ == "__main__":
    unittest.main()
