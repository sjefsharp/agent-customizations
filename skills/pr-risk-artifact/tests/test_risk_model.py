import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "risk_model.py"
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import risk_model

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "pr-context-payment-webhook.json"
NOW = "2026-12-30T19:46:57Z"


def load_context():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class RiskModelTests(unittest.TestCase):
    def test_payment_fixture_metrics(self):
        result = risk_model.compute(load_context(), NOW)
        self.assertEqual(result["metrics"]["failure_chance"]["value"], 74)
        self.assertEqual(result["metrics"]["potential_damage"]["value"], 97)
        self.assertEqual(result["metrics"]["overall_risk_index"]["value"], 71)
        self.assertEqual(result["verdict"]["level"], "high")
        self.assertEqual(result["verdict"]["required_approvals"], 2)
        self.assertEqual(result["verdict"]["requirements"], ["senior review", "staging canary deploy"])

    def test_determinism(self):
        context = load_context()
        first = risk_model.compute(context, NOW)
        second = risk_model.compute(deepcopy(context), NOW)
        self.assertEqual(first, second)

    def test_unknown_increases_uncertainty(self):
        context = load_context()
        context["signals"]["test_coverage_delta"] = None
        context["signals"]["reversibility"] = None
        result = risk_model.compute(context, NOW)
        base = risk_model.compute(load_context(), NOW)
        self.assertGreater(result["metrics"]["overall_risk_index"]["value"], base["metrics"]["overall_risk_index"]["value"])
        self.assertTrue(any("unknown" in factor["evidence"] for factor in result["factors"]))

    def test_verdict_boundaries(self):
        self.assertEqual(risk_model.verdict_for(24), "low")
        self.assertEqual(risk_model.verdict_for(25), "medium")
        self.assertEqual(risk_model.verdict_for(49), "medium")
        self.assertEqual(risk_model.verdict_for(50), "high")
        self.assertEqual(risk_model.verdict_for(74), "high")
        self.assertEqual(risk_model.verdict_for(75), "critical")

    def test_metrics_clamp_at_one_hundred(self):
        context = load_context()
        context["diff"]["files_changed"] = 1000
        context["diff"]["additions"] = 100000
        context["diff"]["deletions"] = 100000
        context["signals"]["affected_domains"] = list(risk_model.DOMAIN_WEIGHTS)
        context["signals"]["ci_conclusion"] = "failure"
        context["signals"]["security_sensitive"] = True
        context["signals"]["data_migration"] = True
        context["signals"]["public_api_change"] = True
        context["signals"]["infrastructure_change"] = True
        context["signals"]["reversibility"] = "low"
        context["signals"]["test_coverage_delta"] = -100
        result = risk_model.compute(context, NOW)
        self.assertEqual(result["metrics"]["failure_chance"]["value"], 94)
        self.assertEqual(result["metrics"]["potential_damage"]["value"], 100)
        self.assertLessEqual(result["metrics"]["overall_risk_index"]["value"], 100)

    def test_input_fingerprint_changes_with_context(self):
        context = load_context()
        first = risk_model.input_fingerprint(context)
        changed = deepcopy(context)
        changed["diff"]["files_changed"] = 15
        self.assertNotEqual(first, risk_model.input_fingerprint(changed))

    def test_cli_rejects_outside_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            context = root / "context.json"
            context.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
            outside = root.parent / "outside-risk.json"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--context", str(context), "--out", str(outside)],
                capture_output=True, text=True, cwd=root,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(outside.exists())


if __name__ == "__main__":
    unittest.main()
