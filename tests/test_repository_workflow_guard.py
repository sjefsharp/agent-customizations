import os
import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))


class SkillTargetTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        hook = Path(__file__).resolve().parents[1] / "hooks" / "repository_workflow_guard.py"
        with patch.dict(os.environ, {"HERMES_HOME": str(self.root), "HERMES_WORKFLOW_REPOSITORY": str(self.root),
                                     "HERMES_WORKFLOW_ORIGIN": "example/customizations",
                                     "HERMES_WORKFLOW_AUTHOR_SKILLS": "1"}):
            self.guard = runpy.run_path(str(hook))

    def test_file_creation_cannot_add_profile_local_customizations(self):
        for path in ("skills/new-skill/SKILL.md", "hooks/new_hook.py"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "linked feature worktree"):
                self.guard["pre_tool"]({"tool_name": "write_file", "cwd": str(self.root),
                                        "tool_input": {"path": str(self.root / path)}})

    def test_running_from_primary_allows_selected_worktree_files(self):
        main = self.root / "main"
        worktree = main / ".worktrees/task"
        guard = self.guard["pre_tool"]
        with patch.dict(guard.__globals__, {
            "REPO": main, "RELEASE": main,
            "checkout": lambda path: worktree if path.is_relative_to(worktree) else main,
            "selected_skill_worktree": lambda: worktree,
        }):
            guard({"tool_name": "write_file", "tool_input": {"path": str(worktree / "skills/demo/SKILL.md")}})
            guard({"tool_name": "write_file", "tool_input": {"path": str(worktree / "hooks/demo.py")}})
            with self.assertRaisesRegex(ValueError, "linked feature worktree"):
                guard({"tool_name": "write_file", "tool_input": {"path": str(main / "skills/demo/SKILL.md")}})

    def test_skill_file_edits_use_the_session_worktree(self):
        main = self.root
        authoring = main / ".worktrees/authoring"
        workflow = main / ".worktrees/workflow"
        guard = self.guard["pre_tool"]
        with patch.dict(guard.__globals__, {
            "REPO": main, "RELEASE": main,
            "checkout": lambda path: workflow if path.is_relative_to(workflow) else authoring,
            "selected_skill_worktree": lambda: authoring,
        }):
            guard({"tool_name": "write_file", "cwd": str(workflow),
                   "tool_input": {"path": str(workflow / "skills/demo/SKILL.md")}})
            with self.assertRaisesRegex(ValueError, "this session's linked worktree"):
                guard({"tool_name": "write_file", "cwd": str(workflow),
                       "tool_input": {"path": str(authoring / "skills/demo/SKILL.md")}})

    def test_worktree_can_start_from_remote_with_unfinished_work_elsewhere(self):
        main = self.root / "main"
        guard = self.guard["pre_tool"]
        (main / ".worktrees/unfinished").mkdir(parents=True)
        with patch.dict(guard.__globals__, {
            "REPO": main, "checkout": lambda path: main,
            "worktrees": lambda: [{"worktree": str(main / ".worktrees/unfinished"),
                                   "branch": "refs/heads/feat/unfinished"}],
            "default_checkout_clean": lambda: True,
            "base_matches_remote": lambda ref: ref == "refs/remotes/origin/main",
        }):
            def command(base):
                return {"tool_name": "terminal", "tool_input": {
                    "workdir": str(main), "command": "git worktree add -b feat/task .worktrees/task " + base,
                }}

            validate = guard.__globals__["validate_worktree_creation"]
            with patch.dict(validate.__globals__, {
                "MANAGED_WORKTREES": main / ".worktrees",
                "git": lambda *args: SimpleNamespace(returncode=0, stdout=" M unfinished.md"),
            }):
                guard(command("origin/main"))
                with self.assertRaisesRegex(ValueError, "Fetch origin"):
                    guard(command("main"))
                with self.assertRaisesRegex(ValueError, "starting revision"):
                    guard(command("feat/other"))

    def test_pre_verify_only_continues_when_new_skill_has_findings(self):
        worktree = self.root / ".worktrees/task"
        verify = self.guard["pre_verify"]
        path = Path("skills/demo")
        payload = {"cwd": str(worktree), "extra": {"coding": True, "changed_paths": [str(path / "SKILL.md")]}}
        protect = []
        with patch.dict(verify.__globals__, {
            "checkout": lambda target: worktree,
            "git": lambda *args: SimpleNamespace(stdout="base", check_returncode=lambda: None),
            "added_skill_paths": lambda *args, **kwargs: [path],
            "check_packages": lambda *args: [],
            "protect_pushed_pull_request_worktree": protect.append,
        }):
            self.assertIsNone(verify(payload))
            self.assertEqual(protect, [worktree])
            with patch.dict(verify.__globals__, {"check_packages": lambda *args: ["Invalid skill"]}):
                self.assertEqual(verify(payload)["action"], "continue")
                self.assertIsNone(verify({**payload, "extra": {**payload["extra"], "attempt": 1}}))

    def test_create_checks_draft_and_target_without_writing(self):
        check = self.guard["verify_skill_targets"]
        create = {"action": "create", "name": "example-skill", "category": "architecture",
                  "content": "---\nname: example-skill\ndescription: Use when testing verified skills.\n---\n\n# Example skill\n"}
        check(create, self.root)
        self.assertFalse((self.root / "skills/architecture/example-skill").exists())
        with self.assertRaisesRegex(ValueError, "S01"):
            check(dict(create, content="# Missing frontmatter"), self.root)
        with self.assertRaisesRegex(ValueError, "without symlinked paths"):
            check(dict(create, category="../hooks"), self.root)
        with self.assertRaisesRegex(ValueError, "more than once"):
            check({"operations": [create, create]}, self.root)
        destination = self.root / "skills/architecture/example-skill"
        destination.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "requires a new package"):
            check(create, self.root)

    def test_reference_validation_rejects_drafts_and_created_packages(self):
        name = "example-skill"
        content = "---\nname: example-skill\ndescription: Use when testing verified skills.\nversion: 1.0.0\n---\n\n# Example skill\n"
        draft = {"action": "create", "name": name, "content": content}
        expected = "S01 skills-ref: Unexpected fields in frontmatter: version"
        with self.assertRaisesRegex(ValueError, expected):
            self.guard["verify_skill_targets"](draft, self.root)

        path = Path("skills") / name
        (self.root / path).mkdir(parents=True)
        (self.root / path / "SKILL.md").write_text(content, encoding="utf-8")
        issues = list(self.guard["check_packages"](self.root, [path]))
        self.assertEqual(len(issues), 1)
        self.assertIn(expected, issues[0])

    def test_existing_skill_edits_are_routed_to_worktree_file_tools(self):
        check = self.guard["verify_skill_targets"]
        for operation in ({"action": "patch", "name": "existing-skill"},
                          {"action": "write_file", "name": "existing-skill", "file_path": "scripts/main.py"}):
            with self.subTest(operation=operation), self.assertRaisesRegex(ValueError, "worktree file tools"):
                check(operation, self.root)

    def test_non_authoring_profiles_block_skill_mutations(self):
        guard = self.guard["pre_tool"]
        operation = {"action": "write_file", "name": "external-skill", "file_path": "scripts/source.py",
                     "file_content": "value = 1  # prohibited"}
        with patch.dict(guard.__globals__, {"AUTHOR_SKILLS": False}):
            with self.assertRaisesRegex(ValueError, "disabled for this profile"):
                guard({"tool_name": "skill_manage", "tool_input": operation})

    def test_stash_and_autostash_are_blocked_for_terminal_and_code_execution(self):
        for name, args in (
            ("terminal", {"command": "git -C /tmp stash list"}),
            ("terminal", {"command": "git pull --autostash"}),
            ("execute_code", {"code": "terminal(command='git stash push')"}),
        ):
            with self.subTest(name=name, args=args), self.assertRaisesRegex(ValueError, "stash and autostash"):
                self.guard["pre_tool"]({"tool_name": name, "cwd": str(self.root), "tool_input": args})

    def test_audit_records_only_created_packages(self):
        target = self.root / "skills/example-skill"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("# Missing frontmatter", encoding="utf-8")
        payload = {"tool_name": "skill_manage", "tool_input": {"action": "create", "name": target.name},
                   "extra": {"result": '{"success": true, "staged": true}'}}
        observer = self.guard["post_tool"]
        log = self.root / "logs/skill-creation-audit.jsonl"
        observer(payload)
        self.assertFalse(log.exists())
        payload["extra"]["result"] = '{"success": true}'
        with patch.dict(observer.__globals__, {"selected_skill_worktree": lambda: self.root}):
            observer(payload)
        self.assertIn('"passed": false', log.read_text())

    def test_audit_requires_a_full_base_commit(self):
        for base in ("main", "--output=audit.txt"):
            with self.subTest(base=base), self.assertRaisesRegex(ValueError, "full Git base revision"):
                self.guard["added_skill_paths"](self.root, base)


if __name__ == "__main__":
    unittest.main()
