"""A throwaway vault, indexed, for the vault-graph test suite.

Every vault test builds a small vault of its own rather than touching the real one, so
the suite is safe to run anywhere and its results do not depend on what a session
happened to capture that day.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest

import _vgutil  # noqa: F401  (puts the package on sys.path)
from specitout.config import load_config
from specitout.vault.db import open_db
from specitout.vault.indexer import index_vault


def note(title, body="", *, links=(), tags=(), keywords=(), type_=None, project=None,
         status=None, confidence=None, extra_fm=""):
    """A note file's text. `links` are (target, rel, weight) triples."""
    fm = [f"title: {title}"]
    if type_:
        fm.append(f"type: {type_}")
    if project:
        fm.append(f"project: {project}")
    if status:
        fm.append(f"status: {status}")
    if confidence:
        fm.append(f"confidence: {confidence}")
    if tags:
        fm.append(f"tags: [{', '.join(tags)}]")
    if keywords:
        fm.append(f"keywords: [{', '.join(keywords)}]")
    if links:
        fm.append("links:")
        for target, rel, weight in links:
            fm += [f"  - target: {target}", f"    rel: {rel}", f"    weight: {weight}"]
    return "---\n" + "\n".join(fm) + extra_fm + "\n---\n\n" + body + "\n"


class VaultFixture(unittest.TestCase):
    """Subclass and set `FILES` (relative path → note text) plus optional `CONFIG`."""

    FILES: dict[str, str] = {}
    CONFIG: dict = {}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="vault-test-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.vault = os.path.join(self.tmp, "vault")
        for rel, text in self.FILES.items():
            self.write(rel, text)
        self.config_path = os.path.join(self.tmp, "cfg.json")
        settings = {"logs": {"enabled": False, "dir": os.path.join(self.tmp, "logs")},
                    "monitor": {"enabled": False}}
        settings.update(self.CONFIG)
        with open(self.config_path, "w") as fh:
            json.dump(settings, fh)
        self.cfg = load_config({"vault": self.vault,
                                "db": os.path.join(self.tmp, "graph.sqlite"),
                                "config": self.config_path})
        self.index(full=True)

    # ── the vault on disk ────────────────────────────────────────────────────

    def write(self, rel, text):
        path = os.path.join(self.vault, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(text)
        return path

    def read(self, rel):
        with open(os.path.join(self.vault, rel)) as fh:
            return fh.read()

    def remove(self, rel):
        os.remove(os.path.join(self.vault, rel))

    def index(self, full=False):
        return index_vault(self.cfg, full=full, quiet=True)

    def db(self):
        """A read-only handle on the graph, as the query functions take."""
        handle = open_db(self.cfg["db"], readonly=True, create=False)
        self.addCleanup(handle.close)
        return handle

    # ── running the CLI exactly as an agent would ────────────────────────────

    def vg(self, *args, expect_ok=True, env=None):
        """Run `vg` as a subprocess and return (parsed stdout, CompletedProcess).

        Through the CLI, not the functions underneath, because the contract agents rely
        on is the process's: one JSON object on stdout, nothing on stderr, exit zero.
        """
        proc, _ = _vgutil.run_vg(["--config", self.config_path, "--vault", self.vault,
                                  "--db", os.path.join(self.tmp, "graph.sqlite"), *args], env=env)
        if expect_ok:
            self.assertEqual(proc.returncode, 0, f"vg {' '.join(args)} failed: {proc.stderr}")
        try:
            return json.loads(proc.stdout), proc
        except ValueError:
            return None, proc

    # ── the daily query log ──────────────────────────────────────────────────

    @property
    def log_env(self):
        """Environment that turns the daily log on, into this fixture's own directory."""
        # Logging tests stand in for real use, so they log as an agent (test actors are left out of curation).
        return {"VG_LOG_DIR": os.path.join(self.tmp, "logs"), "VG_LOG_ENABLED": "1", "SPECITOUT_ACTOR": "agent:fixture"}

    def log_events(self, kind=None):
        """Every event in this fixture's log directory, oldest first."""
        directory = os.path.join(self.tmp, "logs")
        if not os.path.isdir(directory):
            return []
        out = []
        for name in sorted(os.listdir(directory)):
            with open(os.path.join(directory, name)) as fh:
                out += [json.loads(line) for line in fh if line.strip()]
        return [e for e in out if kind is None or e.get("event") == kind]
