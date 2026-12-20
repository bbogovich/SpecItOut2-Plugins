#!/usr/bin/env python3
"""`vio health` and screens without a mockup (R-VIBE-025 C1 to C4, F-DOCS-12 C4), in a scratch directory under $TMPDIR.

    python3 tests/test_vibe_health_mockups.py

A design tier of three screens, then of 131 with no pack, a project without a design tier, and the cases where the
documents or the tier cannot be read: the output stays one JSON document and the status never turns red for mockups.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIO = str(ROOT / "bin" / "vio")
VIO_DOCS = str(ROOT / "bin" / "vio-docs")
sys.path.insert(0, str(ROOT / "scripts"))
EXEMPT_ADVICE = "screen(s) without a mockup or exemption: draw them or run vio-docs mockups exempt"
NO_PACK_ADVICE = "design tier names no mockup pack: vio-docs mockups pack <id>"
NEW_KEYS = ("mockups", "screens_without_mockup", "mockups_unavailable")


def screen(docs: Path, n: int, extra: str = "") -> None:
    d = docs / "design" / "screens" / f"SCR-GEN-{n:03d}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "screen.md").write_text(f"---\nid: SCR-GEN-{n:03d}\ntitle: Screen {n}\nstatus: draft\nversion: pending\nrev: 0\n"
                                 f"area: GEN\nmaturity: draft\nkind: window\n{extra}---\nE1: a | b | c\n")


class HealthMockups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vibeitout-hm-")).resolve()
        (cls.tmp / "home").mkdir()
        cls.env = {**os.environ, "HOME": str(cls.tmp / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        cls.env.pop("SPECITOUT_RUN", None)
        cls.init("ui", "yes")
        cls.init("plain", "no")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def init(cls, name, design):
        r = subprocess.run([VIO, "init", "--name", name, "--layout", "prototype", "--dir", str(cls.tmp), "--impl-kind", "cli",
                            "--lang", "python", "--design", design, "--description", "d", "--apply"],
                           cwd=cls.tmp, env=cls.env, capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, r.stdout + r.stderr

    def health(self, name="ui"):
        r = subprocess.run([VIO, "health"], cwd=self.tmp / name, env=self.env, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)                                   # one JSON document

    def docs(self, name="ui"):
        return self.tmp / f"{name}.docs"

    def vio_docs(self, *args):
        r = subprocess.run([VIO_DOCS, "--root", str(self.docs()), *args], env=self.env, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def set_pack(self, pack):
        p = self.docs() / ".specitout" / "docs.json"
        cfg = json.loads(p.read_text())
        if pack is None:
            cfg["tiers"]["design"].pop("mockups", None)
        else:
            cfg["tiers"]["design"]["mockups"] = {"pack": pack}
        p.write_text(json.dumps(cfg, indent=2) + "\n")

    def test_01_no_design_tier_adds_no_keys(self):
        h = self.health("plain")
        for k in NEW_KEYS:
            self.assertNotIn(k, h)
        self.assertNotIn("mockup", h["advice"])
        base = {"project", "since_audit", "since_refactor", "issues_committed", "churn_hot", "large_files", "duplicate_blocks",
                "duplicate_examples", "todo", "tests", "suspects", "unstable_items", "untested_requirements", "uncited_files",
                "code_status", "audit_due", "status", "advice"}
        self.assertEqual(set(h), base)

    def test_02_empty_design_tier_reports_zero_counts(self):
        h = self.health()
        self.assertEqual(h["mockups"], {"drawn": 0, "exempt": 0, "missing": 0, "pack": "base"})
        self.assertEqual(h["screens_without_mockup"], [])
        self.assertNotIn("mockup", h["advice"])

    def test_03_named_pack_missing_screens_are_amber_not_red(self):
        screen(self.docs(), 2)
        screen(self.docs(), 1)
        screen(self.docs(), 3, "mockup: none — a system dialog\n")
        d = self.docs() / "design" / "screens" / "SCR-GEN-004"
        screen(self.docs(), 4)
        (d / "screen.mockitdown").write_text("@Screen {}\n")
        h = self.health()
        self.assertEqual(h["mockups"], {"drawn": 1, "exempt": 1, "missing": 2, "pack": "base"})
        self.assertEqual(h["screens_without_mockup"], ["SCR-GEN-001", "SCR-GEN-002"])
        self.assertIn(f"2 {EXEMPT_ADVICE}", h["advice"])
        self.assertNotIn(NO_PACK_ADVICE, h["advice"])
        self.assertEqual((h["status"], h["code_status"]), ("amber", "green"))

    def test_04_131_screens_no_pack(self):
        for n in range(5, 131 + 5 - 4):                              # with the four above: 132 less one retired below
            screen(self.docs(), n)
        screen(self.docs(), 200, "status: retired\n")
        self.set_pack(None)
        h = self.health()
        self.assertEqual(h["mockups"]["pack"], None)
        self.assertEqual(h["mockups"]["missing"], 129)
        self.assertEqual(sum(h["mockups"][k] for k in ("drawn", "exempt", "missing")), 131)
        self.assertEqual(len(h["screens_without_mockup"]), 129)
        self.assertEqual(h["screens_without_mockup"], sorted(h["screens_without_mockup"]))
        self.assertNotIn("SCR-GEN-200", h["screens_without_mockup"])
        self.assertIn(f"129 {EXEMPT_ADVICE}", h["advice"])
        self.assertIn(NO_PACK_ADVICE, h["advice"])
        self.assertEqual(h["status"], "amber")

    def test_05_exempting_clears_the_signal(self):
        self.vio_docs("mockups", "exempt", "--missing", "--reason", "drawn later", "--issue", "1")
        self.set_pack("base")
        h = self.health()
        self.assertEqual(h["mockups"], {"drawn": 1, "exempt": 130, "missing": 0, "pack": "base"})
        self.assertEqual(h["screens_without_mockup"], [])
        self.assertNotIn("mockup", h["advice"])
        self.assertEqual(h["status"], "green")

    def test_06_unreadable_tier_keeps_health_working(self):
        p = self.docs() / ".specitout" / "docs.json"
        good = p.read_text()
        try:
            p.write_text("{ not json")
            h = self.health()
            self.assertIn("mockups_unavailable", h)
            self.assertNotIn("mockups", h)
            self.assertNotIn("screens_without_mockup", h)
            self.assertNotEqual(h["status"], "red")
        finally:
            p.write_text(good)

    def test_07_no_docs_worktree(self):
        shutil.move(str(self.docs("plain")), str(self.tmp / "plain.docs.away"))
        try:
            h = self.health("plain")
            for k in NEW_KEYS:
                self.assertNotIn(k, h)
        finally:
            shutil.move(str(self.tmp / "plain.docs.away"), str(self.docs("plain")))

    def test_08_library_failures_never_raise(self):
        import vibe_health
        proto = types.SimpleNamespace(docs=self.docs())
        real = vibe_health.docs_tool
        cp = subprocess.CompletedProcess
        cases = {"oserror": OSError("no interpreter"), "timeout": subprocess.TimeoutExpired("x", 1),
                 "import failure": cp([], 1, "", "Traceback\nImportError: no module named sio_mockups"),
                 "not json": cp([], 0, "oops", ""), "wrong shape": cp([], 0, '{"counts": {}}', "")}
        try:
            for label, res in cases.items():
                def fake(*a, _res=res, **k):
                    if isinstance(_res, BaseException):
                        raise _res
                    return _res
                vibe_health.docs_tool = fake
                out = vibe_health.mockup_signals(proto)
                self.assertEqual(list(out), ["mockups_unavailable"], label)
        finally:
            vibe_health.docs_tool = real


if __name__ == "__main__":
    unittest.main()
