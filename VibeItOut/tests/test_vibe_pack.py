#!/usr/bin/env python3
"""`vio init` names the design tier's mockup pack (R-LIFE-029 C1 to C3), in a scratch directory under $TMPDIR.

    python3 tests/test_vibe_pack.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIO = str(ROOT / "bin" / "vio")


class InitPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vibeitout-pack-")).resolve()
        (cls.tmp / "home").mkdir()
        cls.env = {**os.environ, "HOME": str(cls.tmp / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        cls.env.pop("SPECITOUT_RUN", None)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def vio(self, *args):
        r = subprocess.run([VIO, "init", "--layout", "prototype", "--dir", str(self.tmp), *args, "--apply"], cwd=self.tmp,
                           env=self.env, capture_output=True, text=True, timeout=300)
        return r.returncode, json.loads(r.stdout)

    def docs_json(self, name):
        return json.loads((self.tmp / f"{name}.docs" / ".specitout" / "docs.json").read_text())

    def test_01_default_and_named_pack(self):
        rc, d = self.vio("--name", "ui", "--design", "yes")
        self.assertEqual((rc, d["docs_check"]), (0, "OK"), d)
        self.assertEqual(self.docs_json("ui")["tiers"]["design"]["mockups"], {"pack": "base"})
        self.assertNotIn("mockups", (self.tmp / "ui" / ".specitout" / "sdd.json").read_text())
        rc, d = self.vio("--name", "fl", "--design", "yes", "--mockup-pack", "fluent")
        self.assertEqual((rc, d["docs_check"]), (0, "OK"), d)
        self.assertEqual(self.docs_json("fl")["tiers"]["design"]["mockups"], {"pack": "fluent"})

    def test_02_no_design_tier_no_pack(self):
        rc, d = self.vio("--name", "nd", "--design", "no")
        self.assertEqual(rc, 0, d)
        self.assertNotIn("mockups", json.dumps(self.docs_json("nd")))

    def test_03_refusals_write_nothing(self):
        for name, extra in (("a", ["--design", "no", "--mockup-pack", "fluent"]),
                            ("b", ["--design", "yes", "--mockup-pack", "Bad Pack"]),
                            ("c", ["--impl-kind", "cli", "--mockup-pack", "fluent"])):
            rc, d = self.vio("--name", name, *extra)
            self.assertNotEqual(rc, 0, d)
            self.assertFalse((self.tmp / name).exists() or (self.tmp / f"{name}.docs").exists())

    def test_04_pages_workflow_installs_requirements_as_written(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from vibe_init import PAGES_WORKFLOW
        self.assertIn("pip install -r requirements.txt", PAGES_WORKFLOW)
        for word in ("MOCKITDOWN", "mockitdown", "git+"):
            self.assertNotIn(word, PAGES_WORKFLOW)


if __name__ == "__main__":
    unittest.main()
