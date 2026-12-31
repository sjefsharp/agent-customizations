import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "collect_pr_context.py"


def run(command, cwd=None, env=None):
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=True)


def make_repo(root):
    repo = root / "repo"
    repo.mkdir()
    run(["git", "init", "-b", "main"], cwd=repo)
    run(["git", "config", "user.email", "test@example.com"], cwd=repo)
    run(["git", "config", "user.name", "Test"], cwd=repo)
    (repo / "services" / "payment").mkdir(parents=True)
    (repo / "services" / "payment" / "webhook.py").write_text("one\n")
    run(["git", "add", "."], cwd=repo)
    run(["git", "commit", "-m", "initial"], cwd=repo)
    (repo / "services" / "payment" / "webhook.py").write_text("one\ntwo\n")
    (repo / "db" / "migrations").mkdir(parents=True)
    (repo / "db" / "migrations" / "0042.sql").write_text("alter table add column\n")
    run(["git", "add", "."], cwd=repo)
    run(["git", "commit", "-m", "change webhook"], cwd=repo)
    return repo


class CollectContextTests(unittest.TestCase):
    def test_offline_git_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp))
            out = Path(tmp) / "context.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--git-dir", str(repo), "--base", "HEAD~1",
                 "--head", "HEAD", "--no-gh", "--out", str(out),
                 "--coverage-delta", "-1", "--reversibility", "low"],
                capture_output=True, text=True, cwd=tmp,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            context = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(context["schema_version"], "pr-context/1")
            self.assertEqual(context["diff"]["files_changed"], 2)
            self.assertEqual(context["diff"]["additions"], 2)
            self.assertEqual(context["diff"]["deletions"], 0)
            self.assertEqual(len(context["diff"]["changed_files"]), 2)
            self.assertEqual(context["signals"]["affected_domains"], ["data_model", "payments"])
            self.assertTrue(context["signals"]["data_migration"])
            self.assertEqual(context["signals"]["test_coverage_delta"], -1)
            self.assertEqual(context["signals"]["reversibility"], "low")
            self.assertIsNone(context["signals"]["ci_conclusion"])
            self.assertTrue(any("gh enrichment" in warning for warning in context["warnings"]))

    def test_gh_enrichment_with_fake_gh(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp))
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            fake = bindir / "gh"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "if sys.argv[1:3] == ['pr', 'view']:\n"
                "    print(json.dumps({'number': 418, 'url': 'https://github.com/o/r/pull/418', "
                "'title': 'Test PR', 'baseRefName': 'main', 'headRefName': 'feature/x', "
                "'headRefOid': 'a' * 40, 'baseRefOid': 'b' * 40}))\n"
                "elif sys.argv[1:3] == ['pr', 'checks']:\n"
                "    print(json.dumps([{'name': 'unit', 'status': 'completed', 'conclusion': 'success'}, "
                "{'name': 'lint', 'status': 'completed', 'conclusion': 'failure'}, "
                "{'name': 'bench', 'status': 'in_progress', 'conclusion': None}]))\n"
                "else:\n"
                "    sys.exit(1)\n"
            )
            fake.chmod(0o755)
            env = os.environ.copy()
            env["PATH"] = str(bindir) + os.pathsep + env.get("PATH", "")
            out = Path(tmp) / "context.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--repo", "o/r", "--pr", "418", "--git-dir", str(repo),
                 "--base", "HEAD~1", "--head", "HEAD", "--out", str(out),
                 "--coverage-delta", "-1", "--reversibility", "low"],
                capture_output=True, text=True, cwd=tmp, env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            context = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(context["pull_request"]["number"], 418)
            self.assertEqual(context["pull_request"]["head_sha"], "a" * 40)
            self.assertEqual(context["signals"]["ci_conclusion"], "failure")
            self.assertEqual(context["signals"]["ci_total"], 3)
            self.assertEqual(context["signals"]["ci_passed"], 1)
            self.assertEqual(context["signals"]["ci_failed"], 1)
            self.assertTrue(context["source"]["gh"])

    def test_strict_requires_gh_conclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp))
            out = Path(tmp) / "context.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--repo", "o/r", "--pr", "1", "--git-dir", str(repo),
                 "--base", "HEAD~1", "--head", "HEAD", "--out", str(out), "--strict", "--no-gh"],
                capture_output=True, text=True, cwd=tmp,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())

    def test_rejects_output_outside_allowed_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp))
            out = Path(tmp).parent / "outside-context.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--git-dir", str(repo), "--base", "HEAD~1",
                 "--head", "HEAD", "--no-gh", "--out", str(out)],
                capture_output=True, text=True, cwd=tmp,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())

    def test_rejects_option_injection(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp))
            out = Path(tmp) / "context.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--git-dir", str(repo), "--base", "-x",
                 "--head", "HEAD", "--no-gh", "--out", str(out)],
                capture_output=True, text=True, cwd=tmp,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())

    def test_rejects_invalid_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp))
            out = Path(tmp) / "context.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--repo", "bad repo", "--pr", "1", "--git-dir", str(repo),
                 "--base", "HEAD~1", "--head", "HEAD", "--out", str(out)],
                capture_output=True, text=True, cwd=tmp,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
