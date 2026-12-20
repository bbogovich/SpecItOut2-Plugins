#!/usr/bin/env python3
"""VibeItOut's own commands, end to end in a scratch directory under $TMPDIR:
init → issues → run control → commit → health → graduate --check / --freeze / --to.

    python3 tests/test_vibe.py

Needs git (2.42 or later, for `git worktree add --orphan`). The steps that need the bundled issue client
(lib/specitout) are skipped when it does not run. HOME points at the scratch directory, so the issue
client's database and worktrees, and git's identity, never touch the developer's own.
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
SIO = str(ROOT / "bin" / "vio")
SIO_DOCS = str(ROOT / "bin" / "vio-docs")


def have_git() -> bool:
    if not shutil.which("git"):
        return False
    v = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.split()[2].split(".")
    return (int(v[0]), int(v[1])) >= (2, 42)


@unittest.skipUnless(have_git(), "git 2.42+ is required")
class VibeFlow(unittest.TestCase):
    tmp: Path
    env: dict
    client = False

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vibeitout-test-")).resolve()
        (cls.tmp / "home").mkdir()
        cls.env = {**os.environ, "HOME": str(cls.tmp / "home"), "SPECITOUT_ACTOR": "agent:test",
                   "GIT_CONFIG_NOSYSTEM": "1"}
        cls.env.pop("SPECITOUT_RUN", None)
        cls.repo, cls.docs = cls.tmp / "acme", cls.tmp / "acme.docs"

    @classmethod
    def tearDownClass(cls):
        if not os.environ.get("VIBE_KEEP"):
            shutil.rmtree(cls.tmp, ignore_errors=True)

    def sio(self, *args, cwd=None, ok=True) -> tuple[int, dict]:
        r = subprocess.run([SIO, *args], cwd=cwd or self.repo, env=self.env, capture_output=True, text=True, timeout=300)
        try:
            data = json.loads(r.stdout)
        except json.JSONDecodeError:
            self.fail(f"vio {' '.join(args)}: not JSON: {r.stdout[-300:]} {r.stderr[-300:]}")
        if ok:
            self.assertEqual(r.returncode, 0, f"vio {' '.join(args)}: {data}")
        return r.returncode, data

    def git(self, cwd, *args) -> str:
        return subprocess.run(["git", *args], cwd=cwd, env=self.env, capture_output=True, text=True, check=True).stdout.strip()

    # -- init -------------------------------------------------------------------------------------

    def test_01_init_dry_run_writes_nothing(self):
        _, d = self.sio("init", "--name", "acme", "--layout", "prototype", "--dir", str(self.tmp),
                        "--impl-kind", "cli", "--lang", "python", "--description", "An expense tracker.", cwd=self.tmp)
        self.assertTrue(d["dry_run"])
        self.assertIn(".specitout/sdd.json", d["main"])
        self.assertIn(".specitout/docs.json", d["docs"])
        self.assertIn("definition/sources/SRC-1.md", d["docs"])
        self.assertEqual(d["tiers"], ["definition", "specification", "implementation"])   # a cli has no UI
        self.assertFalse(any(f.startswith("design/") for f in d["docs"]))
        self.assertFalse(self.repo.exists())

    def test_02_init_apply(self):
        _, d = self.sio("init", "--name", "acme", "--layout", "prototype", "--dir", str(self.tmp),
                        "--impl-kind", "cli", "--lang", "python", "--description", "An expense tracker.", "--apply", cwd=self.tmp)
        self.assertTrue(d["applied"])
        self.assertEqual(d["docs_check"], "OK")
        branches = self.git(self.repo, "branch", "--format=%(refname:short)").split()
        self.assertEqual(sorted(branches), ["docs", "issues", "main"])
        self.assertEqual(self.git(self.docs, "rev-parse", "--abbrev-ref", "HEAD"), "docs")
        m = json.loads((self.repo / ".specitout" / "sdd.json").read_text())
        self.assertEqual(m["kind"], "prototype")
        self.assertEqual(m["docs"], {"branch": "docs", "worktree": "../acme.docs",
                                     "tiers": ["definition", "specification", "implementation"]})
        self.assertEqual(m["review"], {"preset": "prototype"})
        self.assertIn("audit_every", m["health"])
        s = json.loads((self.repo / ".claude" / "settings.json").read_text())
        self.assertTrue(s["enabledPlugins"]["vibeitout@specitout-plugins"])
        self.assertIn("VibeItOut", (self.repo / "CLAUDE.md").read_text())
        dj = json.loads((self.docs / ".specitout" / "docs.json").read_text())
        self.assertEqual(list(dj["tiers"]), ["definition", "specification", "implementation"])
        for t in ("definition", "specification", "implementation"):
            self.assertTrue((self.docs / t).is_dir(), t)
        self.assertFalse((self.repo / "definition").exists(), "documents must not be on main")
        # the main branch never carries documentation tiers; the docs branch never carries code
        self.assertNotIn("src", self.git(self.docs, "ls-files").split("/"))
        # a second init over it is refused
        rc, d = self.sio("init", "--name", "acme", "--layout", "prototype", "--dir", str(self.tmp), "--apply",
                         cwd=self.tmp, ok=False)
        self.assertEqual(rc, 1)
        self.assertIn("error", d)

    # -- issues and run control ----------------------------------------------------------------------

    def test_03_issues_and_run_control(self):
        rc, d = self.sio("issues", "create", "--title", "Export CSV", "--type", "feature", "--spec-ref", "R-EXP-001",
                         "--body", "> Add CSV export", ok=False)
        type(self).client = rc == 0
        if not self.client:
            self.skipTest(f"issue client unavailable: {d.get('error')}")
        self.sio("issues", "label", "1", "--set", "ready")
        self.sio("issues", "create", "--title", "Filter", "--type", "feature", "--spec-ref", "R-EXP-002", "--depends-on", "1")
        self.sio("issues", "label", "2", "--set", "ready")
        self.sio("issues", "enqueue", "1", "2", "--action", "implement", "--plan")
        _, d = self.sio("run", "status")
        self.assertEqual(d["state"], "stopped")
        actor = self.env.pop("SPECITOUT_ACTOR")       # play hands off planned entries without an actor in the env
        try:
            _, d = self.sio("run", "play")
        finally:
            self.env["SPECITOUT_ACTOR"] = actor
        self.assertEqual(d["state"], "playing")
        self.assertEqual(d["dispatched"], 2, d)
        self.assertNotIn("dispatch_error", d)
        run = d["run"]
        _, d = self.sio("run", "next")
        self.assertEqual(d["issue"], 1, d)            # #2 depends on #1
        self.sio("issues", "start", "1", "--run", run)
        _, d = self.sio("run", "pause")
        self.assertEqual(d["state"], "pausing")
        _, d = self.sio("run", "stop")
        self.assertEqual(d["state"], "interrupted")    # #1 is held
        _, d = self.sio("run", "play")
        self.assertTrue(d["resume_first"])
        self.assertEqual(d["run"], run)
        _, d = self.sio("run", "next")
        self.assertTrue(d.get("held"))
        _, d = self.sio("run", "status")
        self.assertEqual(d["queue"].get("in-progress"), 1)
        self.assertTrue((self.repo / ".specitout" / "run.json").exists())
        self.assertNotIn("run.json", self.git(self.repo, "status", "--porcelain"))

    # -- commit ---------------------------------------------------------------------------------------

    def test_04_commit_refuses_code_without_documents(self):
        with open(self.repo / "src" / "acme" / "cli.py", "a") as f:
            f.write("\n# CSV export\n")
        rc, d = self.sio("commit", "1", "--summary", "CSV export", ok=False)
        self.assertEqual(rc, 1)
        self.assertIn("no document", d["error"])

    def test_05_commit_links_docs_and_code(self):
        with open(self.docs / "implementation" / "narrative" / "index.md", "a") as f:
            f.write("\nThe CLI exports CSV.\n")
        _, d = self.sio("commit", "1", "--summary", "CSV export")
        docs_head = self.git(self.docs, "rev-parse", "HEAD")
        self.assertEqual(d["docs_commit"], docs_head)
        body = self.git(self.repo, "log", "-1", "--format=%B")
        self.assertIn("Issue: #1", body)
        self.assertIn(f"Docs: {docs_head}", body)
        if self.client:
            self.assertIn("Spec-Ref: R-EXP-001", body)
        self.assertIn("Issue: #1", self.git(self.docs, "log", "-1", "--format=%B"))
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")
        self.assertEqual(self.git(self.docs, "status", "--porcelain"), "")

    def test_06_commit_no_doc_change_and_refactor(self):
        with open(self.repo / "README.md", "a") as f:
            f.write("\nTypo fixed.\n")
        _, d = self.sio("commit", "1", "--summary", "Fix a typo", "--no-doc-change", "typo", "--refactor")
        self.assertNotIn("docs_commit", d)
        body = self.git(self.repo, "log", "-1", "--format=%B")
        self.assertIn("No-Doc-Change: typo", body)
        self.assertIn("Refactor: yes", body)

    def test_06b_commit_takes_only_the_named_paths(self):
        settings = self.repo / ".claude" / "settings.json"
        before = settings.read_text()
        settings.write_text(before.rstrip("\n") + "\n\n")                  # a session's settings edit
        (self.repo / "src" / "acme" / "other.py").write_text("# someone else's work\n")
        with open(self.repo / "src" / "acme" / "cli.py", "a") as f:
            f.write("\n# mine\n")
        page = self.docs / "implementation" / "narrative" / "index.md"
        with open(page, "a") as f:
            f.write("\nMine.\n")
        other_doc = self.docs / "implementation" / "narrative" / "architecture" / "index.md"
        with open(other_doc, "a") as f:
            f.write("\nAnother auditor's edit.\n")
        _, d = self.sio("commit", "1", "--summary", "Mine only", "--code", "src/acme/cli.py",
                        "--docs", "implementation/narrative/index.md")
        code_files = self.git(self.repo, "show", "--name-only", "--format=", "HEAD").split()
        doc_files = self.git(self.docs, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(code_files, ["src/acme/cli.py"])
        self.assertIn("implementation/narrative/index.md", doc_files)
        self.assertNotIn("implementation/narrative/architecture/index.md", doc_files)
        left = d.get("left_uncommitted") or []
        self.assertIn("src/acme/other.py", left)
        self.assertNotIn(".claude/settings.json", left)
        # without paths it takes the rest, but never the session's settings
        _, d = self.sio("commit", "1", "--summary", "The rest")
        self.assertNotIn(".claude/settings.json", self.git(self.repo, "show", "--name-only", "--format=", "HEAD").split())
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.repo, env=self.env,
                                capture_output=True, text=True).stdout.splitlines()
        self.assertIn(" M .claude/settings.json", status)
        settings.write_text(before)
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")

    def test_06c_one_side_named_commits_only_that_side(self):
        # R-VIBE-012 TC-3: --docs alone leaves the code, --code alone leaves the documents
        code = self.repo / "src" / "acme" / "cli.py"
        page = self.docs / "implementation" / "narrative" / "index.md"
        with open(code, "a") as f:
            f.write("\n# one side\n")
        with open(page, "a") as f:
            f.write("\nOne side.\n")
        head = self.git(self.repo, "rev-parse", "HEAD")
        _, d = self.sio("commit", "1", "--summary", "Docs only", "--docs", "implementation/narrative/index.md")
        self.assertIn("docs_commit", d)
        self.assertNotIn("code_commit", d)
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), head)
        self.assertIn("src/acme/cli.py", d.get("left_uncommitted") or [])
        with open(page, "a") as f:
            f.write("\nMore.\n")
        docs_head = self.git(self.docs, "rev-parse", "HEAD")
        # --code alone without a reason is refused, naming --docs
        rc, d = self.sio("commit", "1", "--summary", "Code only", "--code", "src/acme/cli.py", ok=False)
        self.assertEqual(rc, 1)
        self.assertIn("--docs", d["error"])
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), head)
        self.assertEqual(self.git(self.docs, "rev-parse", "HEAD"), docs_head)
        # with a reason, only the code is committed
        _, d = self.sio("commit", "1", "--summary", "Code only", "--code", "src/acme/cli.py",
                        "--no-doc-change", "tests only")
        self.assertIn("code_commit", d)
        self.assertNotIn("docs_commit", d)
        self.assertEqual(self.git(self.docs, "rev-parse", "HEAD"), docs_head)
        self.assertIn("implementation/narrative/index.md", d.get("left_uncommitted") or [])
        self.sio("commit", "1", "--summary", "The rest")
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")

    def test_07_commit_refuses_failing_check(self):
        bad = self.docs / "definition" / "features" / "F-1"
        bad.mkdir(parents=True)
        (bad / "requirement.md").write_text("---\nid: F-9\ntitle: wrong id\n---\n")
        head = self.git(self.docs, "rev-parse", "HEAD")
        rc, d = self.sio("commit", "1", "--summary", "broken", ok=False)
        self.assertEqual(rc, 1)
        self.assertIn("check fails", d["error"])
        self.assertEqual(self.git(self.docs, "rev-parse", "HEAD"), head)
        shutil.rmtree(self.docs / "definition" / "features")
        subprocess.run([SIO_DOCS, "--root", str(self.docs), "build"], env=self.env, capture_output=True, check=True)
        self.assertEqual(self.git(self.docs, "status", "--porcelain"), "")

    def test_08_commit_refuses_documents_on_main(self):
        (self.repo / "definition").mkdir()
        (self.repo / "definition" / "x.md").write_text("misplaced\n")
        rc, d = self.sio("commit", "1", "--summary", "misplaced", ok=False)
        self.assertEqual(rc, 1)
        self.assertIn("belong in", d["error"])
        shutil.rmtree(self.repo / "definition")

    # -- health ---------------------------------------------------------------------------------------

    def test_09_health(self):
        dup = "\n".join(f"    total_{i} = compute_value(items, index={i})" for i in range(8)) + "\n"
        (self.repo / "src" / "acme" / "a.py").write_text("def a(items):\n" + dup + "    # TODO tidy\n")
        (self.repo / "src" / "acme" / "b.py").write_text("def b(items):\n" + dup + "    # FIXME later\n")
        with open(self.docs / "implementation" / "narrative" / "architecture" / "index.md", "a") as f:
            f.write("\n- `a.py`, `b.py`: totals.\n")
        self.sio("commit", "1", "--summary", "Totals")
        _, h = self.sio("health")
        for k in ("since_audit", "churn_hot", "large_files", "duplicate_blocks", "todo", "tests", "suspects",
                  "unstable_items", "status", "advice"):
            self.assertIn(k, h)
        self.assertGreaterEqual(h["duplicate_blocks"], 2)
        self.assertEqual(h["todo"], 2)
        self.assertGreaterEqual(h["since_audit"], 3)
        self.assertIn(h["status"], ("green", "amber", "red"))
        _, h = self.sio("health", "--mark-audit")
        self.assertIn("audit_marked", h)
        _, h = self.sio("health")
        self.assertEqual(h["since_audit"], 0)

    def test_10_health_thresholds_from_manifest(self):
        m = json.loads((self.repo / ".specitout" / "sdd.json").read_text())
        m["health"]["thresholds"] = {"dup_amber": 1, "dup_red": 2}
        (self.repo / ".specitout" / "sdd.json").write_text(json.dumps(m, indent=2) + "\n")
        _, h = self.sio("health")
        self.assertEqual(h["status"], "red")
        self.assertIn("duplicated blocks", h["advice"])
        # a per-path line limit: a.py (11 lines) is large under a 5-line limit, unless its glob allows more
        m["health"]["thresholds"] = {"large_file_lines": 5, "large_red": 1}
        (self.repo / ".specitout" / "sdd.json").write_text(json.dumps(m, indent=2) + "\n")
        _, h = self.sio("health")
        self.assertIn("src/acme/a.py", [f for f, _ in h["large_files"]])
        m["health"]["thresholds"]["large_file_limits"] = {"src/acme/*.py": 100}
        (self.repo / ".specitout" / "sdd.json").write_text(json.dumps(m, indent=2) + "\n")
        _, h = self.sio("health")
        self.assertNotIn("src/acme/a.py", [f for f, _ in h["large_files"]])
        self.assertIn("untested_requirements", h)
        # dup_exclude (R-VIBE-014 C10, C11): an excluded file leaves only the duplicate count
        def health_with(**th):
            m["health"]["thresholds"] = th
            (self.repo / ".specitout" / "sdd.json").write_text(json.dumps(m, indent=2) + "\n")
            return self.sio("health")[1]
        h = health_with(dup_exclude=["src/acme/a.py"])
        self.assertEqual(h["duplicate_blocks"], 0)
        self.assertEqual(h["duplicate_examples"], [])
        h = health_with(dup_exclude=["src/other/*"])
        self.assertGreaterEqual(h["duplicate_blocks"], 2)
        n = health_with()["tests"]["source_files"]
        h = health_with(dup_exclude=["src/acme/a.py"], large_file_lines=5, large_red=1)
        self.assertEqual(h["tests"]["source_files"], n)
        self.assertIn("src/acme/a.py", [f for f, _ in h["large_files"]])
        self.git(self.repo, "checkout", "-q", ".specitout/sdd.json")

    def test_10b_import_lines_are_not_duplicated_code(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import vibe_health
        imports = [f"import module_{i}" for i in range(8)]
        code = [f"total_{i} = compute_value(items, index={i})" for i in range(8)]
        self.assertEqual(vibe_health.duplicates({"a.py": imports + ["x = 1"], "b.py": imports + ["y = 2"]}, 6)[0], 0)
        self.assertEqual(vibe_health.duplicates({"a.py": code + ["x = 1"], "b.py": code + ["y = 2"]}, 6)[0], 2)
        for ln in ("import os", "import os, sys as s", "from a.b import c", "from a import (b)", "import {a, b} from 'x';",
                   "import x from 'y'", "import 'x';", "import * as x from \"y\"", "import java.util.*;",
                   "import Foundation", "#include <stdio.h>", "#import \"A.h\"", "@import url(\"a.css\");",
                   "using System.Linq;", "using static System.Math;", "using A = B.C;", "use std::io;",
                   "pub use crate::a::{b, c};", "  from x import y  "):
            self.assertTrue(vibe_health.is_import_line(ln), ln)
        for ln in ("important = 1", "using (var f = Open())", "using (var f = Open()) {", "using var f = Open();",
                   "user = load()", "import (", "from x import (", "import {", "const x = import('y')",
                   "import_all()", "usage = 1"):
            self.assertFalse(vibe_health.is_import_line(ln), ln)

    def set_health(self, audit_every=10, **thresholds):
        m = json.loads((self.repo / ".specitout" / "sdd.json").read_text())
        m["health"]["thresholds"] = thresholds or "defaults"
        m["health"]["audit_every"] = audit_every
        (self.repo / ".specitout" / "sdd.json").write_text(json.dumps(m, indent=2) + "\n")

    def test_10b_audit_due_follows_code_status_and_cadence(self):
        # R-VIBE-015 C9, R-VIBE-016 C4/C5 (TC-4): audit_due and code_status
        if not self.client:
            self.skipTest("issue client unavailable")
        _, h = self.sio("health", "--mark-audit")
        self.assertEqual(h["audit_marked"]["code_status"], h["code_status"])
        base = h["code_status"]
        _, h = self.sio("health")
        self.assertFalse(h["audit_due"], h)
        self.assertIn(h["code_status"], ("green", "amber", "red"))
        self.set_health(dup_amber=1, dup_red=1000)            # code signals worse than at the last audit
        _, h = self.sio("health")
        self.assertEqual(h["code_status"], "amber", h)
        self.assertEqual(h["audit_due"], base == "green", h)
        self.sio("health", "--mark-audit")
        _, h = self.sio("health")
        self.assertFalse(h["audit_due"], h)                   # the same signals as the mark
        self.set_health(dup_amber=1, dup_red=2)
        _, h = self.sio("health")
        self.assertEqual((h["code_status"], h["audit_due"]), ("red", True), h)
        self.sio("health", "--mark-audit")
        self.set_health(audit_every=1)                        # ten issues in the default; one here
        _, h = self.sio("health")
        self.assertFalse(h["audit_due"], h)
        with open(self.repo / "README.md", "a") as f:
            f.write("\nAn issue commit.\n")
        self.sio("commit", "1", "--summary", "One more", "--no-doc-change", "readme")
        _, h = self.sio("health")
        self.assertTrue(h["audit_due"], h)
        self.assertIn("audit due", h["advice"])
        self.sio("health", "--mark-audit")
        self.git(self.repo, "checkout", "-q", ".specitout/sdd.json")

    def test_10c_red_health_holds_features(self):
        # R-VIBE-007 C8, R-VIBE-008 C9-C11 (TC-3, TC-4)
        if not self.client:
            self.skipTest("issue client unavailable")
        _, st = self.sio("run", "status")
        run = st["run"]
        self.sio("issues", "finish", "1", "--run", run, "--result", "done")
        self.sio("issues", "close", "1", "--reason", "completed", "--run", run)
        self.sio("issues", "create", "--title", "Tidy totals", "--type", "feature", "--spec-ref", "A-EXP-001",
                 "--body", "Merge the duplicated totals.", "--label", "refactor", "--label", "ready")
        self.sio("issues", "enqueue", "3", "--action", "implement", "--plan")
        self.set_health(dup_amber=1, dup_red=2)
        _, d = self.sio("run", "next")
        self.assertEqual(d["issue"], 3, d)                    # the refactor goes ahead of the held feature
        self.sio("issues", "start", "3", "--run", run)
        _, d = self.sio("run", "next")
        self.assertEqual((d["issue"], d.get("held")), (3, True), d)       # an entry already held, whatever the health
        self.sio("issues", "finish", "3", "--run", run, "--result", "done")
        self.sio("issues", "close", "3", "--reason", "completed", "--run", run)
        _, d = self.sio("run", "next")
        self.assertIsNone(d["issue"])
        self.assertEqual(d["held_by_health"], [2], d)
        self.assertIn("duplicated blocks", " ".join(d["signals"]))
        self.assertIn("--allow-red", d["override"])
        self.assertEqual(d["state"], "playing")
        self.assertNotIn("tests", json.dumps(d["signals"]))   # health ran without the tests
        _, d = self.sio("run", "play", "--allow-red")
        self.assertTrue(d["allow_red"], d)
        _, d = self.sio("run", "status")
        self.assertTrue(d["allow_red"], d)
        _, d = self.sio("run", "next")
        self.assertEqual(d["issue"], 2, d)
        _, d = self.sio("run", "pause")
        _, d = self.sio("run", "play")
        _, d = self.sio("run", "status")
        self.assertTrue(d["allow_red"], d)                    # a pause and play keep it
        self.assertEqual(d["run"], run)
        self.sio("run", "stop")
        _, d = self.sio("run", "play")
        self.assertNotEqual(d["run"], run)                    # a new run starts without it
        self.assertNotIn("allow_red", d)
        _, d = self.sio("run", "status")
        self.assertNotIn("allow_red", d)
        self.sio("issues", "create", "--title", "Import CSV", "--type", "feature", "--spec-ref", "R-EXP-003",
                 "--body", "> Add CSV import", "--label", "ready")
        self.sio("issues", "enqueue", "4", "--action", "implement", "--plan")
        _, d = self.sio("run", "next")
        self.assertEqual(d["held_by_health"], [4], d)         # red again, and the new run has no override
        self.set_health(dup_amber=1, dup_red=1000)            # amber does not hold it
        _, d = self.sio("run", "next")
        self.assertEqual(d["issue"], 4, d)
        rc, d = self.sio("run", "pause", "--allow-red", ok=False)
        self.assertEqual(rc, 2)
        self.git(self.repo, "checkout", "-q", ".specitout/sdd.json")
        self.sio("run", "stop")

    # -- graduation ------------------------------------------------------------------------------------

    def test_11_graduate_check(self):
        _, d = self.sio("graduate", "--check")
        names = {c["name"]: c["ok"] for c in d["checks"]}
        self.assertTrue(names["vio-docs check (every tier, requires acyclic)"])
        self.assertNotIn("design coverage (features served, screens reached, use cases complete)", names)   # a cli: no design tier
        self.assertTrue(names["main worktree clean"])
        self.assertFalse(names["every requirement has a test case"])   # nothing specified yet
        self.assertFalse(d["ready"])

    def test_12_graduate_freeze(self):
        if self.client:
            self.sio("run", "stop")
        _, d = self.sio("graduate", "--freeze")
        self.assertTrue(d["dry_run"])
        self.assertEqual(self.git(self.repo, "tag", "-l"), "")
        _, d = self.sio("graduate", "--freeze", "--known-gap", "no offline mode", "--apply")
        has_issues = bool(self.git(self.repo, "branch", "--list", "issues"))
        self.assertEqual(sorted(self.git(self.repo, "tag", "-l").split()),
                         ["proto-v0.1.0", "proto-v0.1.0-docs"] + (["proto-v0.1.0-issues"] if has_issues else []))
        self.assertEqual(d["known_gaps"], ["no offline mode"])
        self.assertEqual(self.git(self.repo, "rev-list", "-n1", "proto-v0.1.0-docs"), self.git(self.docs, "rev-parse", "HEAD"))
        rc, d = self.sio("run", "play", ok=False)
        self.assertEqual(rc, 1)
        rc, d = self.sio("graduate", "--freeze", "--apply", ok=False)
        self.assertEqual(rc, 1)

    def test_13_graduate_to_specitout(self):
        prod = self.tmp / "prod"
        _, d = self.sio("graduate", "--to", str(prod), "--name", "Acme", "--layout", "federated")
        self.assertTrue(d["dry_run"])
        self.assertFalse(prod.exists())
        _, d = self.sio("graduate", "--to", str(prod), "--name", "Acme", "--layout", "federated", "--apply")
        for repo in ("Acme-Definition", "Acme-Specification", "Acme"):
            m = json.loads((prod / repo / ".specitout" / "sdd.json").read_text())
            proto = next(r for r in m["references"] if r["name"] == "Proto")
            self.assertEqual(proto["tag"], "proto-v0.1.0")
            self.assertTrue((prod / repo / proto["repository"]).resolve().samefile(self.repo))
            self.assertEqual(m["review"]["preset"], "fast-track")
            self.assertEqual(m["graduated_from"]["known_gaps"], ["no offline mode"])
            self.assertIn(m["graduated_from"]["health"]["status"], ("green", "amber", "red"))
            self.assertTrue(json.loads((prod / repo / ".claude" / "settings.json").read_text())
                            ["enabledPlugins"]["specitout@specitout-plugins"])
        srcs = sorted(p.name for p in (prod / "Acme-Definition" / "definition" / "sources").glob("SRC-*.md"))
        self.assertEqual(srcs, ["SRC-1.md", "SRC-2.md", "SRC-3.md"])
        self.assertIn("specification/", (prod / "Acme-Definition" / "definition" / "sources" / "SRC-2.md").read_text())

    def test_14_usage_errors_are_json_exit_2(self):
        rc, d = self.sio("graduate", "--to", str(self.tmp / "x"), ok=False)
        self.assertEqual(rc, 2)
        rc, d = self.sio("run", "sideways", ok=False)
        self.assertEqual(rc, 2)
        self.assertIn("error", d)
        rc, d = self.sio("health", cwd=self.tmp, ok=False)
        self.assertEqual(rc, 1)


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


@unittest.skipUnless(have_git(), "git is required")
class DesignTier(unittest.TestCase):
    """A prototype with a UI keeps the P79 design tier between the definition and the specification."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vibeitout-design-")).resolve()
        (cls.tmp / "home").mkdir()
        cls.env = {**os.environ, "HOME": str(cls.tmp / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_CONFIG_NOSYSTEM": "1"}
        cls.env.pop("SPECITOUT_RUN", None)
        cls.repo, cls.docs = cls.tmp / "ui", cls.tmp / "ui.docs"

    @classmethod
    def tearDownClass(cls):
        if not os.environ.get("VIBE_KEEP"):
            shutil.rmtree(cls.tmp, ignore_errors=True)

    sio = VibeFlow.sio
    git = VibeFlow.git

    def docs_tool(self, *args, ok=True) -> subprocess.CompletedProcess:
        r = subprocess.run([SIO_DOCS, "--root", str(self.docs), *args], env=self.env, capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, f"vio-docs {' '.join(args)}: {r.stdout[-800:]} {r.stderr[-800:]}")
        return r

    def test_01_init_with_design(self):
        _, d = self.sio("init", "--name", "ui", "--layout", "prototype", "--dir", str(self.tmp), "--impl-kind", "cli",
                        "--lang", "python", "--design", "yes", "--description", "A to-do app.", "--apply", cwd=self.tmp)
        self.assertEqual(d["docs_check"], "OK")
        self.assertEqual(d["tiers"], ["definition", "design", "specification", "implementation"])
        m = json.loads((self.repo / ".specitout" / "sdd.json").read_text())
        self.assertEqual(m["docs"]["tiers"], ["definition", "design", "specification", "implementation"])
        self.assertEqual(m["tiers"]["design"]["source"], "design/")
        dj = json.loads((self.docs / ".specitout" / "docs.json").read_text())
        self.assertEqual(list(dj["tiers"]), ["definition", "design", "specification", "implementation"])
        self.assertEqual(dj["tiers"]["design"]["upstream"], ["definition"])
        self.assertNotIn("design", dj["tiers"]["definition"]["collections"], "screens live in the design tier")
        self.assertIn("SCR-", dj["tiers"]["specification"]["external_prefixes"])
        self.assertTrue((self.docs / "design" / "outline.md").exists())
        self.assertFalse((self.docs / "design" / "templates").exists(), "render templates stay in the plugin")
        mk = (self.docs / "mkdocs.yml").read_text()
        self.assertIn("  - Design:\n      - Overview: design/index.md\n  - Specification:", mk)
        self.assertIn("design", (self.repo / "CLAUDE.md").read_text())

    def test_02_design_items_link_to_the_definition(self):
        write(self.docs / "definition" / "narrative" / "features.md", "---\ntitle: Features\n---\n\n# Features\n\n<!-- slot: main -->\n")
        site = self.docs / "site.yml"
        site.write_text(site.read_text().replace("      - Home: definition/index.md\n",
                                                 "      - Home: definition/index.md\n      - Features: definition/features.md\n"))
        self.docs_tool("new", "F-1", "--page", "features.md", "--title", "Add a task")
        g = self.docs / "design"
        write(g / "areas.md", "# Areas\n\n| Code | Slug | Title | Stage | Personas |\n|---|---|---|---|---|\n| GEN | general | General | | |\n")
        write(g / "outline.md", "# Site outline\n\n- Overview: index.md\n- Use cases: use-cases.md\n- Flows: flows.md\n- Screens: screens.md\n")
        write(g / "narrative" / "use-cases.md", "# Use cases\n\n<!-- each: usecases -->\n")
        write(g / "narrative" / "flows.md", "# Flows\n\n<!-- each: flows -->\n")
        write(g / "narrative" / "screens.md", "# Screens\n\n<!-- each: screens -->\n")
        write(g / "usecases" / "UC-GEN-01" / "usecase.md",
              "---\nid: UC-GEN-01\ntitle: Add a task\nstatus: draft\nversion: pending\nrev: 0\narea: GEN\nmaturity: draft\n"
              "persona: all\nrelease: MVP\nserves: [F-1]\nscreens: [SCR-GEN-01]\n---\nG1: Add a task to the list.\n"
              "S1: The user types the task in SCR-GEN-01 and presses Return.\n")
        write(g / "flows" / "FL-GEN-01" / "flow.md",
              "---\nid: FL-GEN-01\ntitle: Add a task\nstatus: draft\nversion: pending\nrev: 0\narea: GEN\nmaturity: draft\n"
              "realizes: [UC-GEN-01]\n---\nN1: start \"List\" [SCR-GEN-01] → N2\nN2: end \"Task added\"\n")
        write(g / "screens" / "SCR-GEN-01" / "screen.md",
              "---\nid: SCR-GEN-01\ntitle: Task list\nstatus: draft\nversion: pending\nrev: 0\narea: GEN\nmaturity: draft\n"
              "kind: window\nmockup: none — the test draws no mockup\n---\nE1: new task | text field | Return adds it\n")
        self.docs_tool("build")
        self.docs_tool("check")
        uc = (self.docs / "docs" / "design" / "use-cases.md").read_text()
        self.assertIn("**Serves.** [F-1](../definition/features.md#f-1-add-a-task)", uc)
        self.assertIn("[SCR-GEN-01](screens.md#scr-gen-01)", uc)
        sc = (self.docs / "docs" / "design" / "screens.md").read_text()
        self.assertIn("**Use cases:** [UC-GEN-01](use-cases.md#uc-gen-01)", sc)
        mk = (self.docs / "mkdocs.yml").read_text()
        self.assertIn("      - Screens: design/screens.md", mk)
        cov = self.docs_tool("coverage", "--tier", "design").stdout
        self.assertNotIn("F-1:", cov)
        self.assertNotIn("SCR-GEN-01: no use case", cov)

    def test_02b_status_page_has_no_links_into_the_unpublished_ledger(self):
        # the ledger lives at implementation/ledger/, outside the built site: the status page must not link there
        write(self.docs / "specification" / "narrative" / "reqs.md", "---\ntitle: Requirements\n---\n\n# Requirements\n\n<!-- slot: main -->\n")
        site = self.docs / "site.yml"
        site.write_text(site.read_text().replace("      - Home: specification/index.md\n",
                                                 "      - Home: specification/index.md\n      - Requirements: specification/reqs.md\n"))
        self.docs_tool("new", "R-GEN-001", "--tier", "specification", "--page", "reqs.md", "--title", "Add a task")
        self.docs_tool("release", "--bump", "minor", "--summary", "first requirement", "--tier", "specification")
        self.docs_tool("ledger", "record", "R-GEN-001", "--status", "implemented", "--summary", "built", "--issue", "1")
        self.assertTrue((self.docs / "implementation" / "ledger" / "R-GEN-001.md").exists())
        self.docs_tool("ledger", "page")
        page = (self.docs / "implementation" / "narrative" / "requirements-status.md").read_text()
        self.assertIn("| R-GEN-001 | Add a task |", page)
        self.assertNotIn("](../ledger/", page)
        (self.docs / "implementation" / "narrative" / "requirements-status.md").unlink()   # not in this site's nav
        self.docs_tool("build")

    def test_03_hook_guards_design(self):
        def deny(path: Path) -> bool:
            ev = {"cwd": str(self.repo), "tool_name": "Write", "tool_input": {"file_path": str(path)}}
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "vibe.py"), "hook", "pre-tool"], input=json.dumps(ev),
                               env=self.env, capture_output=True, text=True)
            return "deny" in r.stdout
        self.assertTrue(deny(self.repo / "design" / "usecases" / "UC-GEN-02" / "usecase.md"))
        self.assertFalse(deny(self.docs / "design" / "usecases" / "UC-GEN-02" / "usecase.md"))
        self.assertTrue(deny(self.docs / "src" / "app.py"))

    def test_03b_session_start_gives_the_model_rule_once(self):
        """R-PLUG-018 C6, C10: both session-start hooks together give the model rule once; VibeItOut's line has none."""
        home = self.tmp / "home"
        (home / ".claude").mkdir(exist_ok=True)
        (home / ".claude" / "specitout.json").write_text(json.dumps({"models": {"prototype-implementer": "sonnet"}}))
        texts = []
        for script in ("vibe.py", "policy.py"):
            ev = {"cwd": str(self.repo), "session_id": "s-model", "source": "startup"}
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "hook", "session-start"], input=json.dumps(ev),
                               env={**self.env, "CLAUDE_PLUGIN_DATA": str(self.tmp / "data")}, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            texts.append(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        both = "\n".join(texts)
        self.assertIn("VibeItOut prototype", texts[0])
        self.assertNotIn("delegate model", both)
        self.assertNotIn("Model overrides", texts[0])
        self.assertEqual(both.count("Model overrides"), 1, both)
        self.assertIn("prototype-implementer=sonnet", both)

    def test_04_commit_readiness_and_coverage(self):
        _, d = self.sio("commit", "1", "--summary", "define and design: add a task", "--no-doc-change", "documents only")
        self.assertIn("docs_commit", d)
        self.assertIn("design", d["versions"])
        # a feature no design item serves is a coverage gap at graduation
        self.docs_tool("new", "F-2", "--page", "features.md", "--title", "Delete a task")
        self.docs_tool("build")
        self.sio("commit", "1", "--summary", "define: delete a task")
        _, d = self.sio("graduate", "--check")
        cov = next(c for c in d["checks"] if c["name"].startswith("design coverage"))
        self.assertFalse(cov["ok"])
        self.assertIn("F-2: no design item serves this feature", cov["detail"])

    def test_05_graduation_carries_the_design(self):
        _, d = self.sio("graduate", "--freeze", "--apply")
        self.assertIn("design", d)
        prod = self.tmp / "prod"
        self.sio("graduate", "--to", str(prod), "--name", "Todo", "--layout", "consolidated", "--apply")
        srcs = sorted(p.name for p in prod.rglob("definition/sources/SRC-*.md"))
        self.assertEqual(srcs, ["SRC-1.md", "SRC-2.md", "SRC-3.md", "SRC-4.md"])
        src4 = next(prod.rglob("definition/sources/SRC-4.md")).read_text()
        self.assertIn("path design/", src4)
        m = json.loads(next(p for p in prod.rglob(".specitout/sdd.json")).read_text())
        self.assertIn("design_version", next(r for r in m["references"] if r["name"] == "Proto"))


@unittest.skipUnless(have_git(), "git 2.42+ is required")
class AdoptExisting(unittest.TestCase):
    """`vio init --existing` adopts a repository that already has code: its files are kept, only the manifest,
    CLAUDE.md (appended), settings (merged) and .gitignore are written, and the docs worktree goes beside it."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vibeitout-adopt-")).resolve()
        (cls.tmp / "home").mkdir()
        cls.env = {**os.environ, "HOME": str(cls.tmp / "home"), "SPECITOUT_ACTOR": "agent:test", "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        cls.env.pop("SPECITOUT_RUN", None)
        cls.repo, cls.docs = cls.tmp / "Tools", cls.tmp / "Tools.docs"
        cls.repo.mkdir()
        files = {"README.md": "# Tools\n\nHand-written.\n", ".gitignore": "build/\n", "CLAUDE.md": "# Tools\n\nHouse rules.\n",
                 ".claude/settings.json": json.dumps({"permissions": {"allow": ["Bash(make:*)"]}}),
                 "src/tool.py": "print('hi')\n"}
        for rel, text in files.items():
            (cls.repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (cls.repo / rel).write_text(text)
        for cmd in (["init", "-q", "-b", "trunk"], ["add", "-A"], ["commit", "-q", "-m", "code"],
                    ["remote", "add", "origin", "https://github.com/example/tools.git"]):
            subprocess.run(["git", *cmd], cwd=cls.repo, env=cls.env, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        if not os.environ.get("VIBE_KEEP"):
            shutil.rmtree(cls.tmp, ignore_errors=True)

    sio = VibeFlow.sio
    git = VibeFlow.git

    def test_01_refuses_uncommitted_changes(self):
        (self.repo / "scratch.txt").write_text("x")
        try:
            code, d = self.sio("init", "--name", "Tools", "--layout", "prototype", "--dir", str(self.repo), "--existing",
                               "--impl-kind", "cli", "--apply", ok=False)
            self.assertEqual(code, 1)
            self.assertIn("uncommitted", d["error"])
        finally:
            (self.repo / "scratch.txt").unlink()

    def test_02_adopt(self):
        _, d = self.sio("init", "--name", "Tool Set", "--layout", "prototype", "--dir", str(self.repo), "--existing",
                        "--impl-kind", "cli", "--test", "python3 -m unittest", "--apply")
        self.assertEqual(d["docs_check"], "OK", d)
        self.assertEqual(sorted(self.git(self.repo, "show", "--name-only", "--format=", "HEAD").splitlines()),
                         [".claude/settings.json", ".gitignore", ".specitout/sdd.json", "CLAUDE.md"])
        self.assertEqual((self.repo / "README.md").read_text(), "# Tools\n\nHand-written.\n")
        self.assertFalse((self.repo / "tests").exists())
        md = (self.repo / "CLAUDE.md").read_text()
        self.assertTrue(md.startswith("# Tools\n\nHouse rules.\n"), md)
        self.assertIn("Code is on this branch (`trunk`)", md)
        self.assertIn("`../Tools.docs`", md)
        st = json.loads((self.repo / ".claude" / "settings.json").read_text())
        self.assertTrue(st["enabledPlugins"]["vibeitout@specitout-plugins"])
        self.assertIn("Bash(make:*)", st["permissions"]["allow"])
        self.assertIn("Bash(vio:*)", st["permissions"]["allow"])
        self.assertEqual((self.repo / ".gitignore").read_text(), "build/\n.specitout/run.json\n")
        m = json.loads((self.repo / ".specitout" / "sdd.json").read_text())
        self.assertEqual((m["kind"], m["docs"]["worktree"], m["implementation"]["test"]),
                         ("prototype", "../Tools.docs", "python3 -m unittest"))
        self.assertEqual(self.git(self.docs, "branch", "--show-current"), "docs")
        self.assertTrue((self.docs / ".github" / "workflows" / "pages.yml").exists())   # origin is on GitHub
        req = (self.docs / "requirements.txt").read_text()
        self.assertIn("zensical>=0.1.4,<0.2", req)
        self.assertIn("pymdown-extensions>=10,<14", req)        # Zensical 0.1 requires pymdown-extensions 13
        wf = (self.docs / ".github" / "workflows" / "pages.yml").read_text()
        self.assertIn("zensical build --clean", wf)
        self.assertIn('url=%s/">\\n', wf)                     # the root-page fallback keeps its escape

    def test_02b_source_add_lands_on_the_docs_worktree(self):
        for cwd in (self.repo, self.docs):
            r = subprocess.run([SIO, "source", "add", "--title", "A prompt", "--text", "Make it so."], cwd=cwd, env=self.env,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(json.loads(r.stdout)["path"].startswith(str(self.docs / "definition" / "sources")), r.stdout)

    def test_03_refuses_a_second_adoption(self):
        code, d = self.sio("init", "--name", "Tools", "--layout", "prototype", "--dir", str(self.repo), "--existing",
                           "--impl-kind", "cli", "--apply", ok=False)
        self.assertEqual(code, 1)


class Generated(unittest.TestCase):
    """R-VIBE-024 TC-4: the generated implementer's policies, and what a skill says about an agent's model."""

    def test_implementer_first_step_names_exactly_its_policies(self):
        text = (ROOT / "agents" / "prototype-implementer.md").read_text()
        step = text.split("## First: load your policies", 1)[1].split("## ", 1)[0]
        shown = step.split("`vio-policy show ", 1)[1].split("`", 1)[0].split()
        self.assertEqual(sorted(shown), sorted("vibe-flow agent-contract issues-client spec-format change-control docs-sites "
                                               "cost versioning profiles".split()), shown)
        self.assertNotIn("design-format", shown)
        self.assertRegex(step, r"`vio-policy need design-format` when the docs worktree has a design tier")

    def test_a_skill_naming_an_agent_passes_the_listed_override(self):
        named = 0
        for p in (ROOT / "skills").glob("*/SKILL.md"):
            t = p.read_text()
            self.assertNotIn("delegate model", t, p.parent.name)
            if "\nAgents: " in t:
                named += 1
                self.assertIn("the session start lists as that agent's override, else none", t, p.parent.name)
        self.assertGreater(named, 0)


class GeneratedText(unittest.TestCase):
    """The held-feature and audit-due wording of the generated skills and the policies (R-VIBE-024 C13, C14)."""

    def read(self, rel: str) -> str:
        return (ROOT / rel).read_text()

    def test_vibe_run_stops_on_held_by_health_and_never_overrides_unasked(self):
        run = self.read("skills/vibe-run/SKILL.md")
        self.assertIn("held_by_health", run)
        self.assertIn("--allow-red", run)
        self.assertIn("only when the developer asked", run)

    def test_audit_is_due_when_health_says_so(self):
        self.assertIn("audit_due", self.read("skills/vibe-audit/SKILL.md"))
        self.assertIn("`audit_due`", self.read("policies/vibe-audit.md"))
        queue = self.read("policies/vibe-queue.md")
        self.assertIn("held_by_health", queue)
        self.assertIn("--allow-red", queue)

    def test_audit_files_one_issue_and_runs_in_order(self):
        # R-VIBE-024 C12 (TC-4)
        skill = self.read("skills/vibe-audit/SKILL.md")
        pol = self.read("policies/vibe-audit.md")
        self.assertIn("one audit issue", skill)
        self.assertIn("one after another", skill)
        self.assertIn("code-auditor", skill)
        order = ("definition-auditor", "design-auditor", "specification-auditor", "site-auditor")
        pos = [skill.index(a) for a in order]
        self.assertEqual(pos, sorted(pos), skill)
        self.assertIn("one after another", pol)
        self.assertNotIn("parallel", skill + pol)
        for a in order + ("code-auditor",):
            body = self.read(f"agents/{a}.md")
            self.assertNotIn("parallel", body, a)
            self.assertNotRegex(body, r"(?i)file one [`\w-]*\s*audit issue|if none was given", a)
        for a in order:
            self.assertIn("audit issue", self.read(f"agents/{a}.md"), a)

    def test_prototype_policies_say_what_holds_in_a_prototype(self):
        t = self.read("policies/agent-contract.md")
        self.assertNotIn("reviewer failure", t)
        self.assertNotIn("`implemented`", self.read("policies/issues-client.md").split("Starting label")[1].split("Forge token")[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
