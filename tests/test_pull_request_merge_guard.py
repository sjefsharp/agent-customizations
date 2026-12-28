import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "hooks" / "pull_request_merge_guard.py"
spec = importlib.util.spec_from_file_location("guard", PATH)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
SHA = "a" * 40
REPO = "example/project"
QUALITY = {"tests", "Analyze (python)"}
COMMAND = f"gh pr merge 149 --repo {REPO} --squash --match-head-commit {SHA}"


def payload(command, tool="terminal"):
    return {"tool_name": tool, "tool_input": {"command": command}, "cwd": "/tmp"}


class GuardTests(unittest.TestCase):
    def test_unverified_auto_and_admin_are_blocked(self):
        for cmd in ("gh pr merge 149 --squash --auto",
                    "gh pr merge 149 --squash --admin",
                    "cd /tmp && " + COMMAND):
            with self.subTest(cmd=cmd), self.assertRaises(guard.Block):
                guard.inspect(payload(cmd))

    def test_api_and_direct_push_are_blocked(self):
        for cmd in ("gh api repos/example/project/pulls/149/merge -X PUT",
                    "gh api graphql -f query=enablePullRequestAutoMerge",
                    "git push origin HEAD:main"):
            with self.subTest(cmd=cmd), self.assertRaises(guard.Block):
                guard.inspect(payload(cmd))

    def test_code_execution_cannot_merge(self):
        with self.assertRaises(guard.Block):
            guard.inspect(payload(COMMAND, "execute_code"))

    def test_direct_github_merge_tool_is_blocked(self):
        with self.assertRaises(guard.Block):
            guard.inspect({"tool_name": "mcp__github__merge_pull_request", "tool_input": {}})
        with self.assertRaises(guard.Block):
            guard.inspect({"tool_name": "mcp__github__pull_request_write",
                           "tool_input": {"method": "merge"}})

    def test_non_merge_work_is_allowed(self):
        guard.inspect(payload("gh pr checks 149 --repo " + REPO))

    def test_verified_merges_default_to_auto(self):
        cmd = COMMAND
        with patch.object(guard, "verify") as verify:
            self.assertEqual(guard.inspect(payload(cmd)),
                             {"action": "modify", "args": {"command": cmd + " --auto"}})
            verify.assert_called_once_with(REPO, 149, SHA)
            self.assertIsNone(guard.inspect(payload(cmd + " --auto")))
        with patch.object(guard, "verify", side_effect=guard.Block("failed checks")):
            with self.assertRaises(guard.Block):
                guard.inspect(payload(cmd))

    def test_merge_requires_live_verification(self):
        with patch.object(guard, "verify") as verify:
            guard.inspect(payload(COMMAND))
            verify.assert_called_once_with(REPO, 149, SHA)
        with patch.object(guard, "verify", side_effect=guard.Block("pending")):
            with self.assertRaises(guard.Block):
                guard.inspect(payload(COMMAND))

    def test_process_fails_closed_on_bad_input(self):
        p = subprocess.run([sys.executable, str(PATH)], input="not json",
                           text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(p.stdout)["action"], "block")

    def verify_with(self, missing=None, pending=None, failed=None, changed=False,
                    unresolved=False, api_error=False, repo=REPO,
                    required=frozenset({"repo-hygiene"}), review="independent"):
        names = QUALITY | required | {"SonarCloud Code Analysis"}
        pr = dict(state="OPEN", isDraft=False, headRefOid=SHA, baseRefName="main",
                  mergeStateStatus="CLEAN", mergeable="MERGEABLE", reviewDecision="",
                  author={"login": "contributor"})
        def fake_gh(*args):
            if api_error:
                raise guard.Block("API unavailable")
            if args[:2] == ("pr", "view"):
                return {**pr, "headRefOid": "b" * 40} if changed else pr
            if args[0] == "api" and args[1] == "graphql":
                return {"data": {"repository": {"pullRequest": {
                    "headRefOid": SHA, "reviewThreads": {
                        "nodes": [{"isResolved": not unresolved}],
                        "pageInfo": {"hasNextPage": False}}}}}}
            if args[0] == "api" and args[1].endswith("/protection"):
                return {}
            self.assertEqual(args, ("api", f"repos/{repo}/rules/branches/main"))
            return [{"type": "required_status_checks", "parameters": {
                "required_status_checks": [{"context": name} for name in sorted(required)]}}]
        def fake_pages(path):
            if "/reviews?" in path:
                reviewers = {
                    "independent": {"login": "reviewer", "type": "User"},
                    "self": {"login": "contributor", "type": "User"},
                    "stale": {"login": "reviewer", "type": "User"},
                    "codex": {"login": "chatgpt-codex-connector[bot]", "type": "Bot"},
                    "other-bot": {"login": "another[bot]", "type": "Bot"},
                }
                return [[]] if review is None else [[{
                    "user": reviewers[review], "state": "COMMENTED",
                    "commit_id": "b" * 40 if review == "stale" else SHA,
                }]]
            if "check-runs" not in path:
                return [[]]
            return [{"check_runs": [
                {"name": n, "head_sha": SHA,
                 "status": "in_progress" if n == pending else "completed",
                 "conclusion": "failure" if n == failed else "success"}
                for n in names if n != missing]}]
        with patch.object(guard, "gh", side_effect=fake_gh), patch.object(guard, "pages", side_effect=fake_pages):
            guard.verify(repo, 149, SHA)

    def test_complete_checks_pass(self):
        self.verify_with()

    def test_exact_independent_review_is_required(self):
        self.verify_with(review="codex")
        for review in (None, "self", "stale", "other-bot"):
            with self.subTest(review=review), self.assertRaisesRegex(guard.Block, "independent code review"):
                self.verify_with(review=review)

    def test_codex_clean_receipt_requires_verified_bot_and_exact_completed_head(self):
        def receipt(login="chatgpt-codex-connector[bot]", revision=SHA, state="completed", unresolved=False):
            evidence = json.dumps({"code_review": {"commit_sha": revision, "status": state,
                                                   "has_unresolved_findings": unresolved}})
            return {"user": {"type": "Bot", "login": login},
                    "body": "<!-- codex-pull-request-review-summary -->\n"
                            f"<!-- codex-review-state:v1 {evidence} -->"}

        self.assertTrue(guard.has_clean_codex_receipt([receipt()], SHA))
        for item in (receipt(login="other[bot]"), receipt(revision="b" * 40),
                     receipt(state="in_progress"), receipt(unresolved=True)):
            self.assertFalse(guard.has_clean_codex_receipt([item], SHA))

    def test_requirements_come_from_the_target_branch_in_each_repository(self):
        for repo, check in (("example/service", "integration-tests"),
                            ("other/documentation", "build-docs")):
            with self.subTest(repo=repo):
                self.verify_with(repo=repo, required={check})
                with self.assertRaisesRegex(guard.Block, check):
                    self.verify_with(repo=repo, required={check}, missing=check)

    def test_missing_optional_check_and_missing_required_checks_are_distinct(self):
        self.verify_with(missing="tests")
        with self.assertRaisesRegex(guard.Block, "Effective required checks"):
            self.verify_with(required=set())

    def test_missing_pending_failed_changed_or_unresolved_block(self):
        cases = [{"missing": "repo-hygiene"}, {"pending": "Analyze (python)"},
                 {"failed": "SonarCloud Code Analysis"}, {"changed": True},
                 {"unresolved": True}, {"api_error": True}]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(guard.Block):
                self.verify_with(**case)


if __name__ == "__main__":
    unittest.main()
