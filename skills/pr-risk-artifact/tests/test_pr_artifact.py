import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "pr_artifact.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
RISK = FIXTURES / "risk-payment-webhook.json"
DIAGRAM_FLOW = FIXTURES / "diagram-flow.json"
DIAGRAM_SEQUENCE = FIXTURES / "diagram-sequence.json"
DIAGRAM_BEFORE_AFTER = FIXTURES / "diagram-before-after.json"
CRITERIA = FIXTURES / "acceptance-criteria-passing.json"
NOW = "2026-12-30T19:46:57Z"
HEAD = "0123456789abcdef0123456789abcdef01234567"
OTHER_HEAD = "ffffffffffffffffffffffffffffffffffffffff"


class PrArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.artifact = self.dir / "pr-artifact.html"

    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, cwd=self.dir,
        )

    def create(self, diagram=DIAGRAM_FLOW, criteria=None, current_head=None, out=None):
        args = [
            "create", "--risk", str(RISK), "--diagram", str(diagram),
            "--out", str(out or self.artifact), "--now", NOW,
            "--head-sha", HEAD, "--current-head-sha", current_head or HEAD,
        ]
        if criteria:
            args.extend(["--criteria", str(criteria)])
        result = self.run_script(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def manifest(self):
        result = self.run_script("read", str(self.artifact), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_create_read_test_fresh(self):
        self.create()
        manifest = self.manifest()
        self.assertEqual(manifest["schema_version"], "pr-artifact/1")
        self.assertEqual(manifest["risk"]["failure_chance"], 74)
        self.assertEqual(manifest["risk"]["potential_damage"], 97)
        self.assertEqual(manifest["risk"]["overall_risk_index"], 71)
        self.assertEqual(manifest["risk"]["freshness"]["status"], "fresh")
        self.assertEqual(manifest["diagram"]["type"], "flow")
        self.assertEqual(manifest["diagram"]["node_count"], 4)
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_gauge_values_match_manifest(self):
        self.create()
        manifest = self.manifest()
        html = self.artifact.read_text(encoding="utf-8")
        for metric, slot in (
            ("failure_chance", "pr-risk-gauge-failure_chance"),
            ("potential_damage", "pr-risk-gauge-potential_damage"),
            ("overall_risk_index", "pr-risk-gauge-overall_risk_index"),
        ):
            match = re.search(rf'<div id="{slot}">(.*?)</div>', html, re.S)
            self.assertIsNotNone(match)
            value = re.search(r'data-value="(\d+)"', match.group(1))
            self.assertIsNotNone(value)
            self.assertEqual(int(value.group(1)), manifest["risk"][metric])

    def test_stale_artifact_fails_test(self):
        self.create(current_head=OTHER_HEAD)
        manifest = self.manifest()
        self.assertEqual(manifest["risk"]["freshness"]["status"], "stale")
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 1)
        self.assertIn("stale", result.stderr)

    def test_update_regenerates_manifest(self):
        self.create()
        result = self.run_script(
            "update", str(self.artifact), "--risk", str(RISK), "--diagram", str(DIAGRAM_FLOW),
            "--out", str(self.artifact), "--now", NOW, "--head-sha", HEAD,
            "--current-head-sha", OTHER_HEAD,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.manifest()
        self.assertEqual(manifest["risk"]["freshness"]["status"], "stale")
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 1)

    def test_update_prefers_head_of_new_risk_input(self):
        self.create()
        risk = json.loads(RISK.read_text(encoding="utf-8"))
        risk["pr"]["head_sha"] = OTHER_HEAD
        risk_path = self.dir / "new-risk.json"
        risk_path.write_text(json.dumps(risk), encoding="utf-8")
        result = self.run_script(
            "update", str(self.artifact), "--risk", str(risk_path), "--diagram", str(DIAGRAM_FLOW),
            "--now", NOW, "--current-head-sha", OTHER_HEAD,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.manifest()
        self.assertEqual(manifest["pr"]["head_sha"], OTHER_HEAD)
        self.assertEqual(manifest["risk"]["freshness"], {"status": "fresh", "head_sha": OTHER_HEAD})

    def test_create_without_current_head_has_unknown_freshness(self):
        result = self.run_script(
            "create", "--risk", str(RISK), "--diagram", str(DIAGRAM_FLOW),
            "--out", str(self.artifact), "--now", NOW,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.manifest()["risk"]["freshness"], {"status": "unknown", "head_sha": HEAD})
        for check in (("--require-fresh",), ("--head-sha", HEAD)):
            result = self.run_script("test", str(self.artifact), *check)
            self.assertEqual(result.returncode, 1)
            self.assertIn("not fresh: unknown", result.stderr)

    def test_odometer_animation_is_opt_in(self):
        self.create()
        html = self.artifact.read_text(encoding="utf-8")
        media = "@media (prefers-reduced-motion: no-preference)"
        self.assertEqual(html.count("animation: roll"), 1)
        self.assertLess(html.index(media), html.index("animation: roll"))
        self.assertLess(html.index("animation: roll"), html.index("@keyframes sweep"))

    def test_sequence_diagram(self):
        self.create(diagram=DIAGRAM_SEQUENCE)
        manifest = self.manifest()
        self.assertEqual(manifest["diagram"]["type"], "sequence")
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pr_title_is_escaped_in_html(self):
        risk = json.loads(RISK.read_text(encoding="utf-8"))
        risk["pr"]["title"] = '<script>alert("x")</script>'
        risk["pr"]["head"] = "feature/<img src=x>"
        risk_path = self.dir / "risk-escaped.json"
        risk_path.write_text(json.dumps(risk), encoding="utf-8")
        result = self.run_script(
            "create", "--risk", str(risk_path), "--diagram", str(DIAGRAM_FLOW),
            "--out", str(self.artifact), "--now", NOW, "--head-sha", HEAD,
            "--current-head-sha", HEAD,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.artifact.read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn('<script>alert("x")</script>', html)
        self.assertIn("feature/&lt;img src=x&gt;", html)

    def test_sequence_change_styling(self):
        base = json.loads(DIAGRAM_SEQUENCE.read_text(encoding="utf-8"))
        removed = json.loads(json.dumps(base))
        added = json.loads(json.dumps(base))
        for node in removed["nodes"]:
            node["change"] = "removed"
        for edge in removed["edges"]:
            edge["change"] = "removed"
        for node in added["nodes"]:
            node["change"] = "added"
        for edge in added["edges"]:
            edge["change"] = "added"
        removed_path = self.dir / "sequence-removed.json"
        added_path = self.dir / "sequence-added.json"
        removed_path.write_text(json.dumps(removed), encoding="utf-8")
        added_path.write_text(json.dumps(added), encoding="utf-8")
        removed_out = self.dir / "sequence-removed.html"
        added_out = self.dir / "sequence-added.html"
        for diagram, out in ((removed_path, removed_out), (added_path, added_out)):
            result = self.run_script(
                "create", "--risk", str(RISK), "--diagram", str(diagram),
                "--out", str(out), "--now", NOW, "--head-sha", HEAD,
                "--current-head-sha", HEAD,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        removed_html = removed_out.read_text(encoding="utf-8")
        added_html = added_out.read_text(encoding="utf-8")
        self.assertNotEqual(removed_html, added_html)
        self.assertIn("stroke-dasharray=\"6 4\"", removed_html)
        self.assertNotIn("stroke-dasharray=\"6 4\"", added_html)
        self.assertIn("#ef4444", removed_html)
        self.assertIn("#22c55e", added_html)

    def test_external_resource_is_rejected(self):
        self.create()
        html = self.artifact.read_text(encoding="utf-8")
        self.artifact.write_text(
            html.replace("<footer>", '<img src="https://example.com/x.png" alt="x"><footer>'),
            encoding="utf-8",
        )
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 1)
        self.assertIn("external", result.stderr)

    def test_invalid_diagram_fails(self):
        bad = self.dir / "bad-diagram.json"
        bad.write_text(json.dumps({"type": "flow", "nodes": [], "edges": []}), encoding="utf-8")
        result = self.run_script(
            "create", "--risk", str(RISK), "--diagram", str(bad),
            "--out", str(self.artifact), "--now", NOW, "--head-sha", HEAD,
        )
        self.assertEqual(result.returncode, 2)

    def test_acceptance_summary(self):
        self.create(criteria=CRITERIA)
        manifest = self.manifest()
        self.assertEqual(len(manifest["acceptance_criteria"]), 3)
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_before_after_diagram(self):
        self.create(diagram=DIAGRAM_BEFORE_AFTER)
        manifest = self.manifest()
        self.assertEqual(manifest["diagram"]["type"], "before-after")
        result = self.run_script("test", str(self.artifact), "--head-sha", HEAD, "--require-fresh")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_delete_guard(self):
        self.create()
        result = self.run_script("delete", str(self.artifact))
        self.assertEqual(result.returncode, 2)
        self.assertTrue(self.artifact.exists())
        result = self.run_script("delete", str(self.artifact), "--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.artifact.exists())


if __name__ == "__main__":
    unittest.main()
