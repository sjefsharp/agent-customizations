import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "pr_body.py"
sys.path.insert(0, str(SCRIPT.parent))
import pr_body
FIXTURES = Path(__file__).resolve().parent / "fixtures"
RISK = FIXTURES / "risk-payment-webhook.json"
CRITERIA = FIXTURES / "acceptance-criteria.json"
NOW = "2026-12-30T19:46:57Z"


class PrBodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.body = self.dir / "pr-body.md"

    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, cwd=self.dir,
        )

    def create(self):
        result = self.run_script(
            "create", "--risk", str(RISK), "--criteria", str(CRITERIA),
            "--out", str(self.body), "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def manifest(self):
        result = self.run_script("read", str(self.body), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_create_read_update_and_test(self):
        self.create()
        manifest = self.manifest()
        self.assertEqual(manifest["schema_version"], "pr-body/1")
        self.assertEqual(len(manifest["acceptance_criteria"]), 3)
        self.assertTrue(all(item["status"] == "pending" for item in manifest["acceptance_criteria"]))
        self.assertIn("```pr-risk-json", self.body.read_text(encoding="utf-8"))

        result = self.run_script(
            "update", str(self.body), "--set", "AC-01.status=passed",
            "--evidence", "duplicate test ok", "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.manifest()
        ac01 = next(item for item in manifest["acceptance_criteria"] if item["id"] == "AC-01")
        self.assertEqual(ac01["status"], "passed")
        self.assertIn("duplicate test ok", ac01["evidence"])
        self.assertEqual(ac01["commit"], manifest["pr"]["head_sha"])
        self.assertIn("[x] **AC-01**", self.body.read_text(encoding="utf-8"))

        result = self.run_script(
            "update", str(self.body), "--set", "AC-02.status=failed",
            "--evidence", "signature test failed", "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        result = self.run_script("test", str(self.body), "--run-checks", "--workdir", str(self.dir), "--now", NOW)
        self.assertEqual(result.returncode, 1)

        result = self.run_script("test", str(self.body), "--now", NOW)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_dry_run_does_not_write(self):
        result = self.run_script(
            "create", "--risk", str(RISK), "--criteria", str(CRITERIA),
            "--out", str(self.body), "--now", NOW, "--dry-run",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("## Machine-readable manifest", result.stdout)
        self.assertFalse(self.body.exists())

    def test_update_requires_evidence_for_passed(self):
        self.create()
        result = self.run_script("update", str(self.body), "--set", "AC-01.status=passed", "--now", NOW)
        self.assertEqual(result.returncode, 2)
        self.assertIn("without evidence", result.stderr)

    def test_drift_and_repair(self):
        self.create()
        result = self.run_script(
            "update", str(self.body), "--set", "AC-01.status=passed",
            "--evidence", "duplicate test ok", "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.body.read_text(encoding="utf-8")
        self.body.write_text(text.replace("- [x] **AC-01**", "- [ ] **AC-01**", 1), encoding="utf-8")
        result = self.run_script("test", str(self.body), "--now", NOW)
        self.assertEqual(result.returncode, 1)
        self.assertIn("checklist does not match", result.stderr)
        result = self.run_script("test", str(self.body), "--repair", "--now", NOW)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[x] **AC-01**", self.body.read_text(encoding="utf-8"))

    def test_run_checks_pass_with_manual_evidence(self):
        body = self.dir / "passing.md"
        criteria = json.loads((FIXTURES / "acceptance-criteria-passing.json").read_text(encoding="utf-8"))
        criteria["criteria"][2]["required"] = True
        criteria_path = self.dir / "criteria-passing-required.json"
        criteria_path.write_text(json.dumps(criteria), encoding="utf-8")
        result = self.run_script(
            "create", "--risk", str(RISK), "--criteria", str(criteria_path),
            "--out", str(body), "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_script(
            "update", str(body), "--set", "AC-03.status=manual",
            "--evidence", "DB owner approved", "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_script("test", str(body), "--run-checks", "--workdir", str(self.dir), "--now", NOW)
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads(self.run_script("read", str(body), "--format", "json").stdout)
        self.assertTrue(all(
            item["status"] in {"passed", "manual"}
            for item in manifest["acceptance_criteria"]
            if item["required"]
        ))

    def test_delete_guard(self):
        self.create()
        result = self.run_script("delete", str(self.body))
        self.assertEqual(result.returncode, 2)
        self.assertTrue(self.body.exists())
        result = self.run_script("delete", str(self.body), "--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.body.exists())

    def test_redaction_hides_complete_authorization_value(self):
        redacted = pr_body.redact("Authorization: Bearer super-secret-value more text")
        self.assertNotIn("super-secret-value", redacted)
        self.assertIn("<redacted>", redacted)

    def test_manual_without_evidence_is_not_satisfied(self):
        criteria = json.loads((FIXTURES / "acceptance-criteria-passing.json").read_text(encoding="utf-8"))
        criteria_path = self.dir / "criteria-no-evidence.json"
        criteria["criteria"][2]["required"] = True
        for key in ("evidence", "verified_at", "commit"):
            criteria["criteria"][2].pop(key, None)
        criteria_path.write_text(json.dumps(criteria), encoding="utf-8")
        body = self.dir / "manual.md"
        result = self.run_script(
            "create", "--risk", str(RISK), "--criteria", str(criteria_path),
            "--out", str(body), "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for extra in ([], ["--strict"], ["--run-checks", "--workdir", str(self.dir)]):
            result = self.run_script("test", str(body), *extra, "--now", NOW)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("without evidence", result.stderr + result.stdout)

    def test_stale_manual_evidence_is_rejected(self):
        body = self.dir / "passing.md"
        result = self.run_script(
            "create", "--risk", str(RISK),
            "--criteria", str(FIXTURES / "acceptance-criteria-passing.json"),
            "--out", str(body), "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_script(
            "update", str(body), "--set", "AC-03.status=manual",
            "--evidence", "DB owner approved", "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = pr_body.extract_manifest(body.read_text(encoding="utf-8"))
        ac03 = next(item for item in manifest["acceptance_criteria"] if item["id"] == "AC-03")
        ac03["required"] = True
        ac03["commit"] = "e" * 40
        body.write_text(pr_body.replace_manifest_block(body.read_text(encoding="utf-8"), manifest), encoding="utf-8")
        result = self.run_script("test", str(body), "--strict", "--now", NOW)
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not match head", result.stderr + result.stdout)

    def test_failed_rerun_replaces_passing_evidence(self):
        sentinel = self.dir / "sentinel"
        sentinel.touch()
        criteria = [{
            "id": "AC-01", "statement": "Sentinel exists",
            "verification": {"type": "file_exists", "path": "sentinel"},
        }]
        criteria_path = self.dir / "sentinel-criteria.json"
        criteria_path.write_text(json.dumps(criteria), encoding="utf-8")
        result = self.run_script("create", "--risk", str(RISK), "--criteria", str(criteria_path), "--out", str(self.body))
        self.assertEqual(result.returncode, 0, result.stderr)
        check = ("test", str(self.body), "--run-checks", "--workdir", str(self.dir), "--now", NOW)
        result = self.run_script(*check)
        self.assertEqual(result.returncode, 0, result.stderr)
        sentinel.unlink()
        result = self.run_script(*check)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.manifest()["acceptance_criteria"][0]["status"], "failed")
        self.assertIn("missing sentinel", self.manifest()["acceptance_criteria"][0]["evidence"])
        self.assertEqual(self.run_script("test", str(self.body), "--strict").returncode, 1)

    def test_empty_command_is_invalid_before_execution(self):
        self.create()
        body = self.body.read_text(encoding="utf-8")
        manifest = self.manifest()
        for verification in ({"type": "command"}, {"type": "command", "command": ""}, {"type": "command", "command": "  "}):
            with self.subTest(verification=verification):
                manifest["acceptance_criteria"][0]["verification"] = verification
                self.body.write_text(pr_body.replace_manifest_block(body, manifest), encoding="utf-8")
                result = self.run_script("test", str(self.body), "--run-checks", "--workdir", str(self.dir))
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("nonempty verification command", result.stderr)
                self.assertEqual(self.manifest()["acceptance_criteria"][0]["status"], "pending")

    def test_checklist_preserves_backslashes(self):
        criteria = json.loads(CRITERIA.read_text(encoding="utf-8"))
        criteria["criteria"][0]["statement"] = "AC-01 must match \\d+ requests"
        criteria_path = self.dir / "criteria-backslash.json"
        criteria_path.write_text(json.dumps(criteria), encoding="utf-8")
        body = self.dir / "backslash.md"
        result = self.run_script(
            "create", "--risk", str(RISK), "--criteria", str(criteria_path),
            "--out", str(body), "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_script(
            "update", str(body), "--set", "AC-01.status=passed",
            "--evidence", "regex test ok", "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\\d+", body.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
