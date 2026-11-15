#!/usr/bin/env python3
"""The bootstrap templates: metadata, rendering, ranking, and the init plan built from them.

    python3 tests/test_templates.py

Standard library only; nothing is scaffolded or built (that is `sio init --apply` in a scratch dir).
"""
import argparse
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import templates as T  # noqa: E402
import lifecycle as L  # noqa: E402

TOPICS = json.loads((ROOT / "policies" / "registry.json").read_text())["topics"]
KINDS = {"app", "library", "cli", "service", "other"}
REQUIRED = ("id", "title", "kind", "platforms", "language", "targets", "profiles", "build", "test",
            "gitignore", "scaffold", "status", "notes")
NAMES = ["Example", "Media Desk", "my-tool 2"]


def best(kind, platforms=(), framework=None, language=None):
    return T.match(kind, list(platforms), framework, language)[0][1]


class Metadata(unittest.TestCase):
    def test_every_template_json_is_complete_and_consistent(self):
        cat = T.catalogue()
        self.assertGreaterEqual(len(cat), 25)
        for tid, m in cat.items():
            with self.subTest(tid):
                for k in REQUIRED:
                    self.assertIn(k, m)
                self.assertEqual(m["id"], tid)
                self.assertIn(m["kind"], KINDS)
                self.assertIn(m["status"], {"ready", "provisional"})
                self.assertTrue((T.BOOT / tid / "files").is_dir())
                for key in ("scaffold", "post", "remove", "gitignore", "allow"):
                    self.assertIsInstance(m.get(key, []), list)
                self.assertIsInstance(m.get("verified", True), bool)
                self.assertIsInstance(m.get("preference", 0), int)
                if m.get("verified") is False:
                    self.assertIn("NOT VERIFIED", m["notes"])

    def test_every_profile_exists_and_is_a_profile_topic(self):
        derived = set()
        for table in (L.PLATFORM_PROFILE, L.KIND_PROFILE, L.FRAMEWORK_PROFILE, L.LANGUAGE_PROFILE):
            for v in table.values():
                derived.update(v)
        for tid, m in T.catalogue().items():
            derived.update(m["profiles"])
        for p in sorted(derived):
            with self.subTest(p):
                self.assertIn(p, TOPICS)
                self.assertTrue(TOPICS[p].get("profile"), p)
                self.assertTrue((ROOT / "policies" / TOPICS[p]["file"]).exists())

    def test_new_policies_are_within_length(self):
        for p in ("impl-rust", "impl-go", "impl-web", "impl-server", "impl-game", "impl-android"):
            with self.subTest(p):
                words = len((ROOT / "policies" / f"{p}.md").read_text().split())
                self.assertTrue(250 <= words <= 450, f"{p}: {words} words")


class Rendering(unittest.TestCase):
    def test_every_template_renders_with_no_placeholder_left(self):
        for tid, m in T.catalogue().items():
            for name in NAMES:
                with self.subTest(tid=tid, name=name):
                    ctx = T.context(name, m, {"bundle_prefix": "org.acme"})
                    parts = {**T.render(tid, ctx, "common"), **T.render(tid, ctx), **T.render(tid, ctx, "docs-site")}
                    parts[".gitignore"] = T.gitignore(m, ctx)
                    parts[".claude/settings.json"] = T.settings(m, ctx)
                    for path, text in parts.items():
                        self.assertIsNone(T.PH.search(path), path)
                        left = T.PH.search(text)
                        self.assertIsNone(left, f"{tid}:{path}: {left and left.group(0)}")
                        if path.endswith(".json"):
                            json.loads(text)
                    for cmd in m.get("scaffold", []) + m.get("post", []) + m.get("remove", []):
                        self.assertIsNone(T.PH.search(T.fill(cmd, ctx)))

    def test_identifiers_are_valid(self):
        ctx = T.context("my-tool 2", {}, {})
        self.assertRegex(ctx["ident"], r"^[A-Za-z][A-Za-z0-9]*$")
        self.assertRegex(ctx["pkg"], r"^[a-z0-9_]+$")
        self.assertEqual(ctx["bundle_path"], ctx["bundle"].replace(".", "/"))
        self.assertEqual(T.context("9 Lives", {}, {})["ident"], "App9Lives")

    def test_settings_allow_sio_tools_and_build_and_test(self):
        m = T.catalogue()["rust-service"]
        s = json.loads(T.settings(m, T.context("Svc", m, {})))
        self.assertTrue(s["enabledPlugins"]["specitout@specitout-plugins"])
        allow = s["permissions"]["allow"]
        for tool in ("sio", "sio-docs", "sio-policy", "sio-cost", "sio-delegate"):
            self.assertIn(f"Bash({tool}:*)", allow)
        self.assertIn("Bash(cargo build --locked:*)", allow)
        self.assertIn("Bash(cargo test --locked:*)", allow)
        self.assertEqual(len(allow), len(set(allow)))
        self.assertNotIn("/Users/", json.dumps(s))     # shareable: nothing machine-specific

    def test_gitignore_merges_common_defaults_with_template_outputs(self):
        m = T.catalogue()["web-react"]
        gi = T.gitignore(m, T.context("Web", m, {}))
        for line in (".claude/*", "!.claude/settings.json", ".specitout/run.json", "site/", ".env", ".env.*",
                     "!.env.example", ".DS_Store", "Thumbs.db", "!.vscode/extensions.json", "*.log",
                     "node_modules/", "dist/"):
            self.assertIn(line, gi.splitlines())
        self.assertEqual(T.merge_lines(gi, gi), gi)               # idempotent
        merged = T.merge_lines("# scaffolder\nnode_modules\n", gi)
        self.assertTrue(merged.startswith("# scaffolder\nnode_modules\n"))
        self.assertEqual(merged.count("node_modules/"), 1)

    def test_no_junk_files_ship(self):
        for p in T.BOOT.rglob("*"):
            self.assertNotIn(p.name, T.JUNK, str(p))

    def test_docs_site_ignores_its_build_output(self):
        self.assertIn("site/", T.render("generic", T.context("X", {}, {}), "docs-site")[".gitignore"].split())

    def test_manifest_merge_keeps_computed_values(self):
        base = {"project": "tmpl", "upstream": {}, "implementation": {"build": "b", "lockfiles": "committed"}}
        over = {"project": "Real", "implementation": {"build": "computed", "template": "x"}}
        out = T.merge(base, over)
        self.assertEqual(out["project"], "Real")
        self.assertEqual(out["implementation"], {"build": "computed", "template": "x", "lockfiles": "committed"})
        self.assertEqual(out["upstream"], {})
        self.assertEqual(list(out)[0], "project")


class Matching(unittest.TestCase):
    def test_apple(self):
        self.assertEqual(best("app", ["macos", "ios"]), "apple-multiplatform-app")
        self.assertEqual(best("app", ["ios"]), "ios-swiftui-app")
        self.assertEqual(best("app", ["macos"]), "macos-swiftui-app")

    def test_android(self):
        self.assertEqual(best("app", ["android"]), "android-compose-app")
        self.assertEqual(best("library", ["android"]), "android-library")

    def test_rust_and_go(self):
        self.assertEqual(best("cli", language="rust"), "rust-cli")
        self.assertEqual(best("cli", language="go"), "go-cli")
        self.assertEqual(best("cli"), "python-cli")             # Python for utilities
        self.assertEqual(best("library", language="rust"), "rust-library")
        self.assertEqual(best("app", framework="macroquad"), "rust-game")
        self.assertEqual(best("app", framework="egui"), "rust-gui-app")
        self.assertEqual(best("app", ["macos", "windows", "linux"]), "rust-gui-app")   # native before Electron

    def test_servers(self):
        ranked = [t for _, t in T.match("service", ["linux"], None, None)]
        self.assertEqual(ranked[0], "go-service")
        self.assertEqual(ranked[-2:], ["node-prototype-server", "generic"])   # prototype only, never first
        self.assertEqual(best("service", framework="axum"), "rust-service")
        self.assertEqual(best("service", language="csharp"), "dotnet-service")
        self.assertEqual(best("service", language="rust"), "rust-service")

    def test_web(self):
        self.assertEqual(best("app", ["web"]), "web-generic")
        self.assertEqual(best("app", ["web"], "react"), "web-react")
        self.assertEqual(best("app", ["web"], "angular"), "web-angular")
        self.assertEqual(best("app", ["web"], "nextjs"), "web-nextjs")

    def test_generic_is_always_last(self):
        for kind in ("app", "library", "cli", "service"):
            self.assertEqual(T.match(kind, [], None, None)[-1][1], "generic")


class InitPlan(unittest.TestCase):
    def plan(self, **kw):
        a = argparse.Namespace(name="Demo App", impl_kind=kw.get("kind"), platform=kw.get("platform"),
                               targets=kw.get("targets"), framework=kw.get("framework"), lang=kw.get("lang"),
                               deps=None, template=kw.get("template"), bundle_prefix=None)
        d = Path(tempfile.mkdtemp())
        return L.impl_plan(a, d / "Demo App", d / "Demo App-Specification")

    def test_profiles_are_derived(self):
        p = self.plan(kind="service", lang="rust", framework="axum")
        self.assertEqual(p["template"], "rust-service")
        for t in ("impl-server", "impl-rust", "impl-headless"):
            self.assertIn(t, p["block"]["profiles"])
        p = self.plan(kind="app", platform="android", targets="mobile")
        self.assertIn("impl-android", p["block"]["profiles"])
        self.assertIn("impl-mobile", p["block"]["profiles"])
        p = self.plan(kind="app", platform="web", framework="react")
        self.assertIn("impl-web", p["block"]["profiles"])
        p = self.plan(kind="cli", lang="go")
        self.assertIn("impl-go", p["block"]["profiles"])
        p = self.plan(kind="app", framework="macroquad")
        self.assertIn("impl-game", p["block"]["profiles"])

    def test_plan_files_and_manifest_base(self):
        p = self.plan(kind="cli", template="python-cli")
        self.assertIn(".claude/settings.json", p["files"])
        self.assertIn("CLAUDE.md", p["files"])
        self.assertNotIn(".specitout/sdd.json", p["files"])      # merged by cmd_init, not copied
        self.assertNotIn(".specitout/docs.json", p["files"])
        self.assertEqual(p["manifest_base"]["implementation"]["lockfiles"], "committed")
        self.assertEqual(p["docs_base"]["ledger"]["collections"], ["requirements"])
        words = len(re.findall(r"\S+", p["files"]["CLAUDE.md"]))
        self.assertLess(words, 380)


if __name__ == "__main__":
    unittest.main(verbosity=1)
