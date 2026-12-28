import subprocess
import sys
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))

import check_code_comments as checker
import code_comment_guard as hook

try:
    from tools.builtin.files.v4a import parse_v4a_patch
except ImportError:
    NATIVE_HERMES = False
else:
    NATIVE_HERMES = True

class SourcePolicyTests(unittest.TestCase):
    def test_python_comment_and_docstring_are_detected(self):
        source = b'"""Explanation."""\nvalue = 1  # instruction\n'
        self.assertEqual({kind for kind, _, _ in checker.source_comments("source.py", source)}, {"comment", "docstring"})

    def test_strings_and_shebang_are_preserved(self):
        source = b'#!/usr/bin/env python3\nvalue = "# not a comment"\n'
        self.assertEqual(checker.source_comments("source.py", source), [])

    def test_existing_comment_is_not_a_new_comment(self):
        before = b'value = 1  # existing\n'
        after = b'value = 2  # existing\n'
        self.assertEqual(checker.additions("source.py", before, after), [])
        self.assertTrue(checker.additions("source.py", before, after + b'# new\n'))

    def test_renamed_source_keeps_its_comment_baseline(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            def git(*args):
                subprocess.run(["git", "-C", folder, "-c", "user.name=Tests", "-c",
                                "user.email=tests@example.invalid", *args], check=True)
            git("init", "--quiet")
            old = root / "original.py"
            old.write_text("value = 1  # existing\n")
            git("add", "original.py")
            git("commit", "--quiet", "-m", "Original source")
            git("mv", "original.py", "renamed.py")
            self.assertEqual(checker.check(root, "HEAD", ":"), [])
            (root / "renamed.py").write_text("value = 1  # existing\nvalue = 2  # new\n")
            git("add", "renamed.py")
            self.assertIn("renamed.py:2: comment", checker.check(root, "HEAD", ":"))

    def test_javascript_documentation_comment_is_detected(self):
        self.assertTrue(checker.source_comments("source.mjs", b'/** explanation */\nexport const x = 1;\n'))

    def test_work_item_names_are_rejected(self):
        for name in ("test_regression_127", "fix_pr_148", "test_123"):
            self.assertTrue(checker.transient_name(name))
        self.assertFalse(checker.transient_name("test_adr_001_boundary"))

    def test_compound_and_code_execution_are_blocked(self):
        for tool, command in (("terminal", "cd repo && git commit -m change"),
                              ("execute_code", "git commit -m change")):
            with self.assertRaises(ValueError):
                hook.inspect({"tool_name": tool, "tool_input": {"command": command}})

    def test_read_only_commands_are_allowed(self):
        hook.inspect({"tool_name": "terminal", "tool_input": {"command": "git status --short"}})

    def test_common_languages(self):
        for path, content in {
            "source.pyi": "value: int  # explanation",
            "source.cjs": 'const url = "https://example.test"; // explanation',
            "source.mts": "const value: number = 1; /* explanation */",
            "source.tsx": "const x = <div>{/* explanation */}</div>;",
            "source.go": "var x = 1 // explanation",
            "source.rs": "let x = 1; // explanation",
            "source.java": "int x = 1; // explanation",
            "source.cpp": "#include <stdio.h> // explanation",
            "source.sh": "echo 1 # explanation",
            "source.kt": "val x = 1 // explanation",
            "source.swift": "let x = 1 // explanation",
            "source.sql": "SELECT 1; -- explanation",
            "source.css": "a { color: red; /* explanation */ }",
            "source.lua": "local x = 1 -- explanation",
            "source.toml": "x = 1 # explanation",
            "source.ps1": "Write-Host 1 # explanation",
            "Makefile": "target: # explanation",
        }.items():
            with self.subTest(path=path):
                self.assertTrue(checker.source_comments(path, content.encode()))

    def test_write_and_creation_are_blocked_before_disk_changes(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "source.py"
            payload = {"cwd": folder, "tool_name": "write_file",
                       "tool_input": {"path": "source.py", "content": "value = 1  # explanation"}}
            with self.assertRaisesRegex(ValueError, "new comment"):
                hook.inspect(payload)
            self.assertFalse(target.exists())
            payload["tool_input"]["content"] = 'value = "# text"'
            hook.inspect(payload)
            self.assertFalse(target.exists())

    @unittest.skipUnless(NATIVE_HERMES, "Hermes runtime required for its native patch parser")
    def test_patch_creation_blocks_for_both_payload_dialects(self):
        with TemporaryDirectory() as folder:
            patch = "*** Begin Patch\n*** Add File: source.mts\n+const x = 1; // explanation\n*** End Patch"
            for tool, field in (("patch", "patch"), ("apply_patch", "command")):
                with self.subTest(tool=tool), self.assertRaisesRegex(ValueError, "new comment"):
                    hook.inspect({"cwd": folder, "tool_name": tool, "tool_input": {field: patch}})
            self.assertFalse((Path(folder) / "source.mts").exists())

    @unittest.skipUnless(NATIVE_HERMES, "Hermes runtime required for its native patch parser")
    def test_patch_update_preserves_strings_and_refuses_comments(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "source.js"
            target.write_text('const url = "https://example.test";\n')
            prefix = "*** Begin Patch\n*** Update File: source.js\n@@\n-const url = \"https://example.test\";\n"
            suffix = "\n*** End Patch"
            hook.inspect_patch(Path(folder), prefix + '+const url = "https://new.test";' + suffix)
            with self.assertRaisesRegex(ValueError, "new comment"):
                hook.inspect_patch(Path(folder), prefix + '+const url = "https://new.test"; // comment' + suffix)
            self.assertEqual(target.read_text(), 'const url = "https://example.test";\n')

    @unittest.skipUnless(NATIVE_HERMES, "Hermes runtime required for its native patch parser")
    def test_replace_checks_the_whole_file(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "source.py"
            target.write_text("value = 1\n")
            args = {"path": "source.py", "old_string": "value = 1", "new_string": "value = 2  # comment"}
            with self.assertRaisesRegex(ValueError, "new comment"):
                hook.inspect({"cwd": folder, "tool_name": "patch", "tool_input": args})
            self.assertEqual(target.read_text(), "value = 1\n")

    @unittest.skipUnless(NATIVE_HERMES, "Hermes runtime required for its native skill resolver")
    def test_skill_batch_supporting_source_file_is_checked(self):
        operations = [{"action": "create", "name": "fixture-new-skill"},
                      {"action": "write_file", "name": "fixture-new-skill", "file_path": "scripts/test.js",
                       "file_content": "const value = 1; // comment"}]
        with self.assertRaisesRegex(ValueError, "new comment"):
            hook.inspect({"tool_name": "skill_manage", "tool_input": {"operations": operations}})


if __name__ == "__main__":
    unittest.main()
