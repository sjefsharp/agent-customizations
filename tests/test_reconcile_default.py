import json
import os
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

tools_directory = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(tools_directory))

from checkout_status import shared_checkout_status

updater = runpy.run_path(str(tools_directory / "reconcile-default.py"))
reporter = runpy.run_path(str(tools_directory / "report-checkout.py"))


def invoke(repository, *arguments):
    return subprocess.run(
        ["git", "-C", str(repository), "-c", "user.name=Hermes Test",
         "-c", "user.email=hermes@example.invalid", *arguments],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


class ReconcileDefaultTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.remote = self.root / "remote.git"
        self.checkout = self.root / "checkout"
        self.event_path = self.root / "status.json"
        invoke(self.root, "init", "--initial-branch=main", str(self.source))
        self.commit_text(self.source, "first")
        invoke(self.root, "clone", "--bare", str(self.source), str(self.remote))
        invoke(self.source, "remote", "add", "origin", str(self.remote))
        invoke(self.root, "clone", str(self.remote), str(self.checkout))
        self.before = invoke(self.checkout, "rev-parse", "HEAD")

    def commit_text(self, repository, content):
        (repository / "skill.txt").write_text(content, encoding="utf-8")
        invoke(repository, "add", "skill.txt")
        invoke(repository, "commit", "-m", content)
        return invoke(repository, "rev-parse", "HEAD")

    def advance_remote(self):
        revision = self.commit_text(self.source, "second")
        invoke(self.source, "push", "origin", "main")
        return revision

    def reconcile(self):
        updater["reconcile"](self.checkout, self.event_path, {str(self.remote)})
        return json.loads(self.event_path.read_text(encoding="utf-8"))

    def test_status_path_is_shared_and_rejects_symbolic_links(self):
        default_home = self.root / "hermes"
        architect_home = default_home / "profiles/architect"
        architect_home.mkdir(parents=True)
        with patch.dict(os.environ, {"HERMES_HOME": str(default_home)}):
            status = shared_checkout_status()
        with patch.dict(os.environ, {"HERMES_HOME": str(architect_home)}):
            self.assertEqual(shared_checkout_status(), status)
            status.parent.mkdir()
            status.symlink_to(self.event_path)
            with self.assertRaisesRegex(ValueError, "symbolic links"):
                shared_checkout_status()

    def test_equal_then_fast_forward_and_keep_last_update_event(self):
        self.assertEqual(self.reconcile()["status"], "current")
        self.assertEqual(reporter["report"](self.event_path), "")
        target = self.advance_remote()
        event = self.reconcile()
        self.assertEqual(event, {"status": "updated", "branch": "main",
                                 "previous": self.before, "target": target})
        self.assertEqual(invoke(self.checkout, "rev-parse", "HEAD"), target)
        self.assertEqual(invoke(self.checkout, "rev-parse", "origin/main"), target)
        self.assertEqual((self.checkout / "skill.txt").read_text(), "second")
        message = reporter["report"](self.event_path)
        self.assertIn(f"{self.before}...{target}", message)
        self.assertEqual(self.reconcile(), event)
        self.assertEqual(reporter["report"](self.event_path), message)

    def test_local_changes_are_preserved(self):
        target = self.advance_remote()
        (self.checkout / "skill.txt").write_text("unfinished", encoding="utf-8")
        event = self.reconcile()
        self.assertEqual(event["status"], "blocked")
        self.assertEqual(event["reason"], "The primary checkout contains local changes.")
        self.assertEqual(event["target"], target)
        self.assertEqual(invoke(self.checkout, "rev-parse", "HEAD"), self.before)
        self.assertEqual((self.checkout / "skill.txt").read_text(), "unfinished")

    def test_divergence_and_wrong_branch_are_reported(self):
        self.advance_remote()
        local = self.commit_text(self.checkout, "local")
        self.assertIn("diverged", self.reconcile()["reason"])
        self.assertEqual(invoke(self.checkout, "rev-parse", "HEAD"), local)
        invoke(self.checkout, "switch", "-c", "feature")
        self.assertIn("not on the remote default branch", self.reconcile()["reason"])

    def test_remote_failure_is_not_an_update(self):
        self.remote.rename(self.root / "temporarily-offline.git")
        event = self.reconcile()
        self.assertEqual(event["status"], "blocked")
        self.assertIn("ls-remote", event["reason"])
        self.assertEqual(invoke(self.checkout, "rev-parse", "HEAD"), self.before)

    def test_recovers_a_completed_update_after_an_interruption(self):
        target = self.advance_remote()
        event = self.reconcile()
        updater["write_event"](self.event_path, {**event, "status": "updating"})
        self.assertEqual(event["target"], target)
        self.assertEqual(self.reconcile(), event)


if __name__ == "__main__":
    unittest.main()
