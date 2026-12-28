import os
import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch


class SkillTargetTests(unittest.TestCase):
    def test_file_creation_cannot_add_profile_local_customizations(self):
        hook = Path(__file__).resolve().parents[1] / "hooks" / "repository_workflow_guard.py"
        with TemporaryDirectory() as folder:
            with patch.dict(os.environ, {"HERMES_HOME": folder, "HERMES_WORKFLOW_REPOSITORY": folder,
                                         "HERMES_WORKFLOW_ORIGIN": "example/customizations",
                                         "HERMES_WORKFLOW_AUTHOR_SKILLS": "1"}):
                guard = runpy.run_path(str(hook))["pre_tool"]
            for path in ("skills/new-skill/SKILL.md", "hooks/new_hook.py"):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, "linked feature worktree"):
                    guard({"tool_name": "write_file", "cwd": folder, "tool_input": {"path": path}})

    def test_existing_skill_must_resolve_inside_selected_worktree(self):
        hook = Path(__file__).resolve().parents[1] / "hooks" / "repository_workflow_guard.py"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            worktree = root / "worktrees" / "task"
            builtins = ModuleType("tools.skill_manager_tool")
            builtins._resolve_skill_dir = lambda name, category: worktree / "skills" / (category or "") / name
            with patch.dict(os.environ, {"HERMES_HOME": folder, "HERMES_WORKFLOW_REPOSITORY": folder,
                                         "HERMES_WORKFLOW_ORIGIN": "example/customizations"}):
                guard = runpy.run_path(str(hook))["verify_skill_targets"]
            with patch.dict(sys.modules, {"tools.skill_manager_tool": builtins}):
                builtins._find_skill = lambda name: {"path": root / "approved" / "skills" / name}
                with self.assertRaisesRegex(ValueError, "must be written"):
                    guard({"action": "patch", "name": "example"}, worktree)
                builtins._find_skill = lambda name: {"path": worktree / "skills" / "architecture" / name}
                guard({"action": "patch", "name": "example"}, worktree)
                builtins._find_skill = lambda name: None
                guard({"operations": [{"action": "create", "name": "new-skill", "category": "architecture"},
                                      {"action": "write_file", "name": "new-skill"}]}, worktree)
                with self.assertRaisesRegex(ValueError, "must be written"):
                    guard({"action": "create", "name": "example", "category": "../hooks"}, worktree)


if __name__ == "__main__":
    unittest.main()
