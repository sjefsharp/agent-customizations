import os
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import cli_safety


class CliSafetyTests(unittest.TestCase):
    def test_safe_path_accepts_path_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            target = root / "inside.json"
            target.write_text("{}", encoding="utf-8")
            self.assertEqual(cli_safety.safe_path(target, (root,), "file"), target)

    def test_safe_path_rejects_absolute_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            outside = Path(tmp).parent / "outside.json"
            with self.assertRaises(cli_safety.CliError):
                cli_safety.safe_path(outside, (root,), "file")

    def test_safe_path_rejects_relative_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            outside = root.parent / "outside.json"
            old = os.getcwd()
            try:
                os.chdir(root)
                with self.assertRaises(cli_safety.CliError):
                    cli_safety.safe_path("../outside.json", (root,), "file")
            finally:
                os.chdir(old)

    def test_safe_path_rejects_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with tempfile.TemporaryDirectory() as outside_tmp:
                outside = Path(outside_tmp)
                link = root / "link"
                link.symlink_to(outside, target_is_directory=True)
                with self.assertRaises(cli_safety.CliError):
                    cli_safety.safe_path(link / "secret.json", (root,), "file")

    def test_safe_ref_rejects_option_injection(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_ref("-x", "base")
        self.assertEqual(cli_safety.safe_ref("origin/main", "base"), "origin/main")

    def test_safe_repo_rejects_invalid(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_repo("bad repo")
        self.assertEqual(cli_safety.safe_repo("o/r"), "o/r")

    def test_safe_pr_rejects_non_positive(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_pr(0)
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_pr(-1)
        self.assertEqual(cli_safety.safe_pr("418"), 418)

    def test_safe_name_rejects_path_separators(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_name("../artifact")
        self.assertEqual(cli_safety.safe_name("pr-risk-artifact"), "pr-risk-artifact")

    def test_safe_url_rejects_non_github(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_url("https://example.com/pull/1")
        self.assertEqual(cli_safety.safe_url("https://github.com/o/r/pull/1"), "https://github.com/o/r/pull/1")

    def test_safe_now_rejects_naive(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_now("2026-12-30T19:46:57")
        self.assertEqual(cli_safety.safe_now("2026-12-30T19:46:57Z"), "2026-12-30T19:46:57Z")

    def test_safe_sha_rejects_non_hex(self):
        with self.assertRaises(cli_safety.CliError):
            cli_safety.safe_sha("not-a-sha")
        self.assertEqual(cli_safety.safe_sha("a" * 40), "a" * 40)


if __name__ == "__main__":
    unittest.main()