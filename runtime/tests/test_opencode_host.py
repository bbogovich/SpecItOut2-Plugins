"""specitout.hosts.opencode: installing a plugin into OpenCode 2.x (adapter link, skills, agents, policies)."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vgutil  # noqa: F401,E402  (puts the package on sys.path)

from specitout.hosts.opencode import convert_agent, main  # noqa: E402

AGENT = """---
name: vault-librarian
description: Read-only vault researcher: returns a cited briefing.
tools: Bash, Read, Glob, Grep
model: sonnet
---
Body text stays.
"""


def make_plugin(base: Path, name: str) -> Path:
    root = base / name
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": name}))
    (root / "skills" / "vault-query").mkdir(parents=True)
    (root / "skills" / "vault-query" / "SKILL.md").write_text("---\nname: vault-query\ndescription: d\n---\n")
    (root / "agents").mkdir()
    (root / "agents" / "vault-librarian.md").write_text(AGENT)
    (root / "policies").mkdir()
    for p in ("vault-retrieval.md", "vault-capture.md"):
        (root / "policies" / p).write_text("# p\n")
    (root / "hosts" / "opencode" / name).mkdir(parents=True)
    (root / "hosts" / "opencode" / name / "server.ts").write_text("export default {}\n")
    return root


class ConvertTests(unittest.TestCase):
    def test_agent_becomes_an_opencode_subagent(self):
        out = convert_agent(AGENT, "vaultitout", "vault-librarian.md")
        self.assertTrue(out.startswith('---\ndescription: "Read-only vault researcher: returns a cited briefing."\nmode: subagent\n'))
        self.assertIn('{action: edit, resource: "*", effect: deny}', out)      # no Edit/Write
        self.assertNotIn("action: shell", out)                                   # Bash allowed
        self.assertNotIn("model: sonnet", out)                                   # Claude model names dropped
        self.assertTrue(out.endswith("---\nBody text stays.\n"))


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="oc-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.cfg_dir = self.tmp / "config"
        self.vault = make_plugin(self.tmp, "vaultitout")
        self.spec = make_plugin(self.tmp, "specitout")

    def run_main(self, *args):
        return main(["--config-dir", str(self.cfg_dir), *args])

    def test_global_install_check_and_uninstall(self):
        self.cfg_dir.mkdir()
        (self.cfg_dir / "opencode.json").write_text(json.dumps({
            "model": "lmstudio/x", "instructions": ["/old/VaultItOut/policies/vault-retrieval.md", "~/mine.md"]}))
        self.assertEqual(self.run_main("--plugin", str(self.vault), "--check"), 1)
        self.assertEqual(self.run_main("--plugin", str(self.vault)), 0)
        link = self.cfg_dir / "plugins" / "vaultitout"
        self.assertEqual(Path(os.readlink(link)), (self.vault / "hosts" / "opencode" / "vaultitout").resolve())
        cfg = json.loads((self.cfg_dir / "opencode.json").read_text())
        self.assertEqual(cfg["model"], "lmstudio/x")                                 # other keys kept
        self.assertEqual(cfg["skills"], [str((self.vault / "skills").resolve())])
        self.assertEqual(cfg["instructions"], ["~/mine.md",                           # old copy replaced
                                               str((self.vault / "policies" / "vault-retrieval.md").resolve()),
                                               str((self.vault / "policies" / "vault-capture.md").resolve())])
        self.assertIn("mode: subagent", (self.cfg_dir / "agents" / "vault-librarian.md").read_text())
        self.assertEqual(self.run_main("--plugin", str(self.vault), "--check"), 0)
        self.assertEqual(self.run_main("--plugin", str(self.vault), "--uninstall"), 0)
        self.assertFalse(link.exists() or link.is_symlink())
        self.assertFalse((self.cfg_dir / "agents" / "vault-librarian.md").exists())
        self.assertEqual(json.loads((self.cfg_dir / "opencode.json").read_text())["instructions"], ["~/mine.md"])

    def test_project_plugin_needs_a_project_and_installs_there(self):
        with self.assertRaises(SystemExit):
            self.run_main("--plugin", str(self.spec))
        proj = self.tmp / "proj"
        proj.mkdir()
        self.assertEqual(self.run_main("--plugin", str(self.spec), "--project", str(proj)), 0)
        self.assertTrue((proj / ".opencode" / "plugins" / "specitout").is_symlink())
        self.assertTrue((proj / ".opencode" / "agents" / "vault-librarian.md").exists())
        self.assertEqual(json.loads((proj / "opencode.json").read_text())["skills"], [str((self.spec / "skills").resolve())])
        self.assertFalse((self.cfg_dir / "plugins").exists())                         # nothing global

    def test_hand_written_agent_is_left_alone(self):
        (self.cfg_dir / "agents").mkdir(parents=True)
        mine = self.cfg_dir / "agents" / "vault-librarian.md"
        mine.write_text("my own agent\n")
        self.assertEqual(self.run_main("--plugin", str(self.vault)), 1)
        self.assertEqual(mine.read_text(), "my own agent\n")


if __name__ == "__main__":
    unittest.main()
