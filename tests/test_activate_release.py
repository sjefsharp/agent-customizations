import runpy
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

activate = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools" / "activate-release.py"))["activate"]


class ActivationTests(unittest.TestCase):
    def test_exact_merge_activation_and_rollback(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            repository = root / "repository"
            repository.mkdir()
            releases = root / "customizations"

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", str(repository), "-c", "user.name=Tests",
                     "-c", "user.email=tests@example.invalid", *args], text=True,
                ).strip()

            git("init", "--initial-branch=main", "--quiet")
            for name in ("skills", "hooks"):
                (repository / name).mkdir()
            (repository / "skills" / "SKILL.md").write_text("First release\n")
            script = repository / "hooks" / "guard.py"
            script.write_text("version = 1\n")
            git("add", ".")
            git("commit", "--quiet", "-m", "First release")
            first = git("rev-parse", "HEAD")
            git("update-ref", "refs/remotes/origin/main", first)
            active = releases / "current"
            initial = activate(repository, releases, first, "main")
            self.assertEqual(active.resolve(), initial)
            self.assertFalse((initial / "hooks" / "guard.py").stat().st_mode & 0o222)
            script.write_text("version = 2\n")
            git("commit", "--quiet", "-am", "Second release")
            second = git("rev-parse", "HEAD")
            with self.assertRaises(subprocess.CalledProcessError):
                activate(repository, releases, second, "main")
            self.assertEqual(active.resolve(), initial)
            git("update-ref", "refs/remotes/origin/main", second)
            updated = activate(repository, releases, second, "main")
            self.assertEqual(active.resolve(), updated)
            self.assertIn("version = 2", (active / "hooks" / "guard.py").read_text())
            self.assertEqual(activate(repository, releases, first, "main"), initial)
            self.assertEqual(active.resolve(), initial)
            self.assertIn("version = 1", (active / "hooks" / "guard.py").read_text())


if __name__ == "__main__":
    unittest.main()
