"""The forge choice and local-to-forge migration (issues migrate, issues forge), against the stub forge.

A local project whose origin remote is on a forge has an undecided forge: create refuses and
names the choice, sync reports it, `forge --decline` records it. `migrate` creates every local
issue on an empty forge with the same number, pushes the rest through sync, and only then names
the forge in sdd.json; it refuses a forge whose numbers are taken, and resumes its own run.

Run: python3 -m unittest discover -s tests -t tests -p test_issues_migrate.py
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from specitout.issues import api  # noqa: E402
from specitout.issues import migrate as mig  # noqa: E402
from specitout.issues import sync as syncmod  # noqa: E402
from specitout.issues.forge import strip_meta  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402
from specitout.issues.project import parse_remote  # noqa: E402
from specitout.issues.store import read_doc  # noqa: E402

from test_issues_forge import ForgeBase, git  # noqa: E402

A = "agent:test"


class Remotes(unittest.TestCase):
    def test_remote_urls(self):
        cfg = {"forges": {"gitea": ["gitea.lan", {"host": "git.home", "apiBase": "http://git.home:3000/api/v1"}]}}
        gh = parse_remote("git@github.com:acme/widgets.git", cfg)
        self.assertEqual((gh["backend"], gh["owner"], gh["repo"]), ("github", "acme", "widgets"))
        self.assertEqual(parse_remote("https://github.com/acme/widgets", cfg)["repo"], "widgets")
        g = parse_remote("ssh://git@gitea.lan:2222/me/app.git", cfg)
        self.assertEqual((g["backend"], g["apiBase"]), ("gitea", "https://gitea.lan/api/v1"))
        self.assertEqual(parse_remote("http://git.home/me/x.git", cfg)["apiBase"], "http://git.home:3000/api/v1")
        self.assertIsNone(parse_remote("https://gitlab.com/a/b", cfg))
        self.assertIsNone(parse_remote("git@gitea.lan:me/app.git", {}), "an unconfigured host is no forge")


class MigrateBase(unittest.TestCase):
    kind = "github"

    def setUp(self):
        ForgeBase.setUp(self)
        self.forge.issues.clear()
        self.forge.comments.clear()
        self.forge.next_number = 1
        sdd_path = self.proj / ".specitout" / "sdd.json"
        sdd = json.loads(sdd_path.read_text())
        sdd["forge"] = "none"
        sdd.pop("owner"); sdd.pop("repo")
        sdd_path.write_text(json.dumps(sdd))
        git(self.proj, "remote", "add", "origin", "git@github.com:acme/widgets.git")
        git(self.proj, "commit", "-qam", "local")

    def tearDown(self):
        ForgeBase.tearDown(self)

    def sdd(self):
        return json.loads((self.proj / ".specitout" / "sdd.json").read_text())

    def local_issues(self):
        """Three issues: #2 closed with a comment, #3 with priority, dependency and spec refs."""
        self.sdd_choice("declined")
        api.create(self.ctx, project=self.P, title="Crash on launch", issue_type="bug", body="It crashes.", actor=A)
        api.create(self.ctx, project=self.P, title="Old typo", issue_type="bug", actor=A)
        api.comment(self.ctx, project=self.P, n=2, body="Fixed in passing.", actor=A)
        api.close(self.ctx, project=self.P, n=2, reason="completed", actor=A)
        api.create(self.ctx, project=self.P, title="Slow start", issue_type="bug", priority="high",
                   depends_on=["1"], spec_refs=["app/app-shell.md#r-app-004"], actor=A)
        self.sdd_choice(None)

    def sdd_choice(self, choice):
        sdd = self.sdd()
        sdd.pop("forgeChoice", None)
        if choice:
            sdd["forgeChoice"] = choice
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(sdd))

    def migrate(self, **kw):
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        return mig.migrate(self.ctx, project=self.P, api_base=base, actor=A, pause=0, **kw)


class Choice(MigrateBase):
    def test_create_refuses_until_the_forge_is_chosen(self):
        with self.assertRaises(IssueError) as e:
            api.create(self.ctx, project=self.P, title="x", issue_type="bug", actor=A)
        self.assertTrue(e.exception.details["forge_undecided"])
        self.assertEqual(e.exception.details["detected"]["repo"], "widgets")
        self.assertIn("issues migrate --to github", str(e.exception))
        self.assertEqual(self.forge.requests, [], "nothing reaches the forge")

    def test_sync_reports_the_undecided_forge_and_changes_nothing(self):
        row = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertTrue(row["forge_undecided"])
        self.assertEqual(self.sdd()["forge"], "none")

    def test_decline_is_recorded_and_asked_no_more(self):
        out = mig.forge_status(self.ctx, project=self.P, decline=True)
        self.assertTrue(out["declined"] and out["chosen"] and not out["undecided"])
        self.assertEqual(self.sdd()["forgeChoice"], "declined")
        self.assertEqual(api.create(self.ctx, project=self.P, title="x", issue_type="bug", actor=A)["created"]["id"], 1)
        self.assertNotIn("forge_undecided", api.sync(self.ctx, project=self.P)["synced"][0])

    def test_owner_and_repo_come_from_the_remote_when_sdd_names_only_the_forge(self):
        sdd = self.sdd()
        sdd["forge"] = "github"
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(sdd))
        p = self.ctx.project(self.P)
        self.assertEqual((p.owner, p.repo), ("acme", "widgets"))


class Migrate(MigrateBase):
    def test_dry_run_changes_nothing(self):
        self.local_issues()
        out = self.migrate()
        self.assertTrue(out["dry_run"])
        self.assertEqual((out["issues"], out["open"], out["to_create"]), (3, 2, 3))
        self.assertEqual(self.forge.issues, {})
        self.assertEqual(self.sdd()["forge"], "none")

    def test_every_issue_keeps_its_number_and_its_fields(self):
        self.local_issues()
        out = self.migrate(apply=True)
        self.assertTrue(out["migrated"])
        self.assertEqual(sorted(self.forge.issues), [1, 2, 3])
        self.assertEqual([self.forge.issues[n]["title"] for n in (1, 2, 3)], ["Crash on launch", "Old typo", "Slow start"])
        self.assertEqual(self.forge.issues[2]["state"], "closed")
        self.assertEqual(self.forge.issues[1]["state"], "open")
        _, meta = strip_meta(self.forge.issues[1]["body"])
        self.assertEqual((meta["type"], meta["actor"]), ("bug", A))
        fmeta = {}
        for c in self.forge.comments.get(3, []):
            fmeta.update(syncmod.parse_metadata(strip_meta(c["body"])[0]) or {})
        self.assertEqual(fmeta.get("depends-on"), ["Widgets#1"])
        self.assertEqual(fmeta.get("priority"), "high")
        self.assertEqual(fmeta.get("spec-refs"), ["app/app-shell.md#r-app-004"])
        bodies = [strip_meta(c["body"])[0] for c in self.forge.comments.get(2, [])]
        self.assertIn("Fixed in passing.", bodies)
        sdd = self.sdd()
        self.assertEqual((sdd["forge"], sdd["owner"], sdd["repo"]), ("github", "acme", "widgets"))
        doc = read_doc(self.ctx.store(self.ctx.project(self.P)).dir / "issue-00003.md")
        self.assertEqual(doc.values["forge-number"], 3)
        self.assertFalse(doc.values.get("pending"), doc.values.get("pending"))
        self.assertEqual(doc.values.get("depends-on"), ["Widgets#1"])
        self.assertEqual(out["sync"].get("pending"), 0, out["sync"])
        # afterwards the forge numbers new issues, and both sides agree
        self.assertEqual(api.create(self.ctx, project=self.P, title="Next", issue_type="bug", actor=A)["created"]["id"], 4)
        again = api.sync(self.ctx, project=self.P)["synced"][0]
        self.assertEqual((again["pending"], again["conflicted"], again.get("missing_on_forge")), (0, 0, None), again)

    def test_a_forge_with_a_pull_request_is_refused(self):
        self.local_issues()
        self.forge.issues[1] = {"number": 1, "title": "A PR", "state": "open", "body": "", "pull_request": {"url": "x"},
                                "labels": [], "user": {"login": "b"}, "created_at": "2026-09-01T10:00:00Z",
                                "updated_at": "2026-09-01T10:00:00Z"}
        self.forge.next_number = 2
        with self.assertRaises(IssueError) as e:
            self.migrate(apply=True)
        self.assertIn("pull request", str(e.exception))
        self.assertEqual(len(self.forge.issues), 1)
        self.assertEqual(self.sdd()["forge"], "none")

    def test_an_interrupted_migration_resumes(self):
        self.local_issues()
        self.forge.issues[1] = {"number": 1, "title": "Crash on launch", "state": "open", "body": "It crashes.",
                                "labels": [], "assignees": [], "user": {"login": "tokenuser"},
                                "created_at": "2026-09-21T00:00:00Z", "updated_at": "2026-09-21T00:00:00Z"}
        self.forge.next_number = 2
        out = self.migrate(apply=True)
        self.assertEqual(out["already_created"], 1)
        self.assertEqual(sorted(self.forge.issues), [1, 2, 3])
        self.assertEqual(self.forge.issues[3]["title"], "Slow start")

    def test_only_the_forge_fields_reach_sdd_json(self):
        """A caller's view of the project (VibeItOut's prototype shim) is never written back."""
        from specitout.issues import project as projmod
        real = projmod.resolve

        def shim(*a, **k):
            p = real(*a, **k)
            p.sdd = {**p.sdd, "kind": "implementation", "prototype": True}
            return p
        sdd = self.sdd(); sdd["kind"] = "prototype"
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(sdd))
        projmod.resolve = shim
        try:
            mig.forge_status(self.ctx, project=self.P, decline=True)
            after = self.sdd()
            self.assertEqual((after["kind"], "prototype" in after, after["forgeChoice"]), ("prototype", False, "declined"))
            self.sdd_choice(None)
            self.migrate(apply=True)
        finally:
            projmod.resolve = real
        after = self.sdd()
        self.assertEqual((after["kind"], "prototype" in after, "forgeChoice" in after), ("prototype", False, False))
        self.assertEqual((after["forge"], after["owner"], after["repo"]), ("github", "acme", "widgets"))

    def test_an_empty_store_just_names_the_forge(self):
        out = self.migrate(apply=True)
        self.assertEqual(out["issues"], 0)
        self.assertEqual(self.sdd()["forge"], "github")


FAKE_GH = r"""#!/usr/bin/env python3
import json, subprocess, sys
a = sys.argv[1:]
open(LOG, "a").write(json.dumps(a) + "\n")
if a[:2] == ["auth", "status"]:
    print(json.dumps({"hosts": {"github.com": [{"state": "success", "active": True, "login": "acme"}]}}))
elif a[:2] == ["repo", "create"]:
    src = a[a.index("--source") + 1]
    subprocess.run(["git", "-C", src, "remote", "add", "origin", f"git@github.com:{a[2]}.git"], check=True)
"""


class Create(MigrateBase):
    """A new project with no remote: `forge` lists what gh can create, `forge --create` makes it."""

    def setUp(self):
        super().setUp()
        git(self.proj, "remote", "remove", "origin")
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.log = self.tmp / "gh.log"
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH.replace("LOG", repr(str(self.log))))
        gh.chmod(0o755)
        self.path = os.environ["PATH"]
        os.environ["PATH"] = f"{self.bin}:/usr/bin:/bin"          # no real gh or gt

    def tearDown(self):
        os.environ["PATH"] = self.path
        super().tearDown()

    def calls(self):
        return [json.loads(x) for x in self.log.read_text().splitlines()]

    def test_no_remote_lists_what_can_be_created(self):
        out = mig.forge_status(self.ctx, project=self.P)
        self.assertEqual([(a["backend"], a["user"]) for a in out["can_create"]], [("github", "acme")])
        self.assertIn("--create", out["next"])

    def test_create_makes_the_repository_and_names_the_forge(self):
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        out = mig.create_repo(self.ctx, project=self.P, backend="github", name="widgets", api_base=base, actor=A)
        create = next(c for c in self.calls() if c[:2] == ["repo", "create"])
        self.assertEqual(create[2], "acme/widgets")
        self.assertIn("--private", create)
        self.assertIn("--push", create)
        self.assertEqual(out["created"], "acme/widgets")
        sdd = self.sdd()
        self.assertEqual((sdd["forge"], sdd["owner"], sdd["repo"]), ("github", "acme", "widgets"))
        self.assertEqual(api.create(self.ctx, project=self.P, title="First", issue_type="bug", actor=A)["created"]["id"], 1)
        self.assertIn(1, self.forge.issues)

    def test_create_refuses_with_a_remote_or_without_a_signed_in_cli(self):
        with self.assertRaises(IssueError) as e:
            mig.create_repo(self.ctx, project=self.P, backend="gitea", actor=A)
        self.assertIn("gt auth login", str(e.exception))
        git(self.proj, "remote", "add", "origin", "git@github.com:acme/widgets.git")
        with self.assertRaises(IssueError):
            mig.create_repo(self.ctx, project=self.P, backend="github", actor=A)
        self.assertFalse(any(c[:2] == ["repo", "create"] for c in self.calls()))


if __name__ == "__main__":
    unittest.main()
