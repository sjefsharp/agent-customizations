import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
VALIDATOR = REPO / "skills/skill-quality-assurance/scripts/validate_skill_md.py"


def run_validator(skill_root, *args):
    return subprocess.run(
        ["python3", "-B", str(VALIDATOR), "--skill", str(skill_root), *args],
        capture_output=True,
        text=True,
    )


def parse_report(result):
    return json.loads(result.stdout)


def write_skill(root, text, extra_files=None, evals=None):
    root.mkdir(parents=True, exist_ok=True)
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    for relative, content in (extra_files or {}).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    if evals is not None:
        eval_path = root / "evals.yaml"
        eval_path.write_text(evals, encoding="utf-8")
    return root


def base_skill(description="Use when testing skill structure."):
    return (
        "---\n"
        "name: fixture-skill\n"
        f"description: {description}\n"
        "license: MIT\n"
        "---\n"
        "\n"
        "## Body\n"
        "\n"
        "Text.\n"
    )


def long_skill(entries, headings, total_lines=101):
    lines = ["---", "name: fixture-skill", "description: Use when testing long documents.", "license: MIT", "---", "", "## Table of Contents", ""]
    counts = {}
    toc = []
    for heading in headings:
        base = heading.lower().replace(' ', '-')
        count = counts.get(base, 0)
        anchor = base if count == 0 else f'{base}-{count + 1}'
        counts[base] = count + 1
        toc.append(f"- [{heading}](#{anchor})")
    lines.extend(toc)
    lines.extend(["", *(f"## {heading}" for heading in headings), ""])
    padding = total_lines - len(lines)
    if padding < 0:
        raise ValueError("fixture too small")
    lines.extend(f"p{index}" for index in range(padding))
    return "\n".join(lines) + "\n"


def rule_status(report, rule):
    for result in report["results"]:
        if result["rule"] == rule:
            return result
    return None


def has_rule_severity(report, rule, severity):
    return any(result["rule"] == rule and result["severity"] == severity for result in report["results"])


class S01Tests(unittest.TestCase):
    def test_reference_validator_rejects_nonstandard_frontmatter(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest = base_skill().replace("license: MIT", "license: MIT\nversion: 1.0.0")
            root = write_skill(Path(folder) / "fixture-skill", manifest)
            result = run_validator(root, "--format", "json")
            finding = rule_status(parse_report(result), "S01")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(finding["severity"], "BLOCKER")
            self.assertIn("skills-ref: Unexpected fields in frontmatter: version", finding["evidence"])

    def test_xml_tag_in_description_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", "---\nname: fixture-skill\ndescription: Use when <extract> text.\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S01")["severity"], "BLOCKER")

    def test_xml_tag_with_attributes_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(
                Path(folder) / "fixture-skill",
                "---\nname: fixture-skill\n"
                'description: Use when <extract sensitive="true" type="text"> text.\n'
                "---\n\nBody.\n",
            )
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S01")["severity"], "BLOCKER")

    def test_xml_tag_after_comparison_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(
                Path(folder) / "fixture-skill",
                "---\nname: fixture-skill\n"
                "description: Use when x < y and <extract> text.\n"
                "---\n\nBody.\n",
            )
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S01")["severity"], "BLOCKER")
            self.assertIn("description_xml_tag=true", result.stdout)

    def test_comparison_text_is_not_treated_as_xml(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(
                Path(folder) / "fixture-skill",
                base_skill() + "\nUse when 0 < value < 100 and <b and c > text.\n",
            )
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(rule_status(report, "S01")["status"], "pass")

    def test_reserved_name_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "claude-tools", "---\nname: claude-tools\ndescription: Use when reserved name fixture.\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S01")["severity"], "BLOCKER")

    def test_vague_name_is_minor(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "utils", "---\nname: utils\ndescription: Use when vague name fixture.\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            finding = rule_status(report, "S01")
            self.assertEqual(finding["severity"], "MINOR")

    def test_missing_trigger_is_minor(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", "---\nname: fixture-skill\ndescription: Checks fixtures.\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S01")["severity"], "MINOR")

    def test_description_length_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", f"---\nname: fixture-skill\ndescription: \"Use when {'x' * (1024 - 9)}\"\n---\n\nBody.\n")
            self.assertEqual(run_validator(root, "--format", "json").returncode, 0)
            root = write_skill(Path(folder) / "fixture-skill", f"---\nname: fixture-skill\ndescription: \"Use when {'x' * (1025 - 9)}\"\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(parse_report(result), "S01")["severity"], "BLOCKER")

    def test_name_length_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / ("a" * 64), f"---\nname: {'a' * 64}\ndescription: Use when testing name length.\n---\n\nBody.\n")
            self.assertEqual(run_validator(root, "--format", "json").returncode, 0)
            root = write_skill(Path(folder) / ("a" * 65), f"---\nname: {'a' * 65}\ndescription: Use when testing name length.\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(parse_report(result), "S01")["severity"], "BLOCKER")


class S03Tests(unittest.TestCase):
    def test_plain_toc_entries_pass(self):
        text = long_skill(["Body", "More"], ["Body", "More"])
        text = text.replace("- [Body](#body)\n- [More](#more)", "- Body\n- More")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S03")["status"], "pass")

    def test_plain_toc_entries_with_trailing_whitespace_pass(self):
        text = long_skill(["Body", "More"], ["Body", "More"])
        text = text.replace("- Body\n- More", "- Body   \n- More\t")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S03")["status"], "pass")

    def test_duplicate_h2_requires_both_entries(self):
        text = long_skill(["Setup", "Setup", "Body"], ["Setup", "Setup", "Body"], total_lines=120)
        text = text.replace("- [Setup](#setup)\n- [Setup](#setup-2)", "- [Setup](#setup)")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S03")["severity"], "BLOCKER")

    def test_duplicate_plain_toc_entries_get_distinct_slugs(self):
        text = long_skill(["Setup", "Setup", "Body"], ["Setup", "Setup", "Body"], total_lines=120)
        text = text.replace("- [Setup](#setup)\n- [Setup](#setup-2)", "- Setup\n- Setup")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S03")["status"], "pass")

    def test_duplicate_h2_requires_first_entry_when_only_last_exists(self):
        text = long_skill(["Setup", "Setup"], ["Setup", "Setup"], total_lines=120)
        text = text.replace("- [Setup](#setup)\n- [Setup](#setup-2)", "- [Setup](#setup-2)")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S03")["severity"], "BLOCKER")
            self.assertIn("setup", rule_status(report, "S03")["evidence"])

    def test_same_document_link_does_not_fail_s08(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(
                Path(folder) / "fixture-skill",
                base_skill() + "\nSee [guide](references/guide.md).\n",
                {"references/guide.md": "# Guide\n\n## Usage\n\nSee [Usage](guide.md#usage).\n"},
            )
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S08")["status"], "pass")

    def test_nested_reference_requires_toc(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"references/sub/deep.md": "Deep.\n" + "\n".join(f"p{i}" for i in range(120)) + "\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S03")["severity"], "BLOCKER")

    def test_contents_colon_heading_passes(self):
        text = long_skill(["Body"], ["Body"])
        text = text.replace("- [Body](#body)", "- [Contents](#contents)\n- [Body](#body)")
        text = text.replace("## Table of Contents", "## Contents:")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S03")["status"], "pass")

    def test_contents_colon_heading_does_not_require_self_entry(self):
        text = long_skill(["Body"], ["Body"])
        text = text.replace("## Table of Contents", "## Contents:")
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", text)
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S03")["status"], "pass")


class S04Tests(unittest.TestCase):
    def test_windows_path_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee [guide](scripts\\guide.md).\n", {"scripts/guide.md": "Guide.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S04")["severity"], "BLOCKER")

    def test_windows_inline_path_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `C:\\Users\\alice\\guide.md`.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S04")["severity"], "BLOCKER")

    def test_indented_fenced_missing_command_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n  ```bash\n  python scripts/missing.py\n  ```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_fenced_option_before_missing_script_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython -B scripts/missing.py\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_fenced_quoted_missing_command_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython \"scripts/missing.py\"\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_fenced_value_option_before_missing_script_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython -W error scripts/missing.py\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_bash_flag_before_missing_script_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\nbash -e scripts/missing.sh\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_absolute_command_without_scripts_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython /usr/local/bin/tool.py\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_inline_fragment_reference_is_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `missing.md#usage`.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_inline_fragment_reference_to_existing_file_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `references/guide.md#usage`.\n", {"references/guide.md": "Guide.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")
            self.assertEqual(rule_status(report, "S08")["status"], "pass")

    def test_command_in_reference_resolves_against_skill_root(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(
                Path(folder) / "fixture-skill",
                base_skill() + "\nSee [usage](references/usage.md).\n",
                {
                    "references/usage.md": "Run the validator.\n\n```bash\npython scripts/validate_fixture.py\n```\n",
                    "scripts/validate_fixture.py": "def validate_fixture_markdown(text):\n    return text\n",
                },
            )
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_fenced_module_argument_is_not_a_script(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython -m pytest scripts/test_foo.py\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_python_stdin_argument_is_not_treated_as_script(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython - scripts/output.py <<'PY'\nprint(1)\nPY\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_numeric_comparison_in_description_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(
                Path(folder) / "fixture-skill",
                '---\nname: fixture-skill\ndescription: "Use when checking numeric constraints such as 0 < value < 100 and count > 1."\n---\n\nBody.\n',
            )
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S01")["status"], "pass")

    def test_node_preload_before_missing_script_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\nnode -r fs scripts/missing.js\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_node_eval_argument_is_not_treated_as_script(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + '\n```bash\nnode -e "console.log(process.argv.slice(1))" scripts/missing.js\n```\n')
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_node_eval_long_option_argument_is_not_treated_as_script(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + '\n```bash\nnode --eval "console.log(process.argv.slice(1))" scripts/missing.js\n```\n')
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_node_require_before_missing_script_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\nnode --require fs scripts/missing.js\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_fenced_missing_command_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython scripts/missing.py\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_fenced_non_path_commands_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\n```bash\npython --version\nls scripts/\n```\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_symlink_escape_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            (root / "references").mkdir(parents=True, exist_ok=True)
            (root / "references" / "link.md").symlink_to("/etc/passwd")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S04")["severity"], "BLOCKER")

    def test_inline_path_outside_allowlist_is_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `data/missing.csv`.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S04")["severity"], "MAJOR")

    def test_inline_path_outside_allowlist_passes_when_exists(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `templates/report.j2`.\n", {"templates/report.j2": "Hello.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S04")["status"], "pass")

    def test_symlinked_reference_file_outside_is_blocker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee [guide](references/guide.md).\n")
            outside = Path(folder) / "outside"
            outside.mkdir()
            (outside / "guide.md").write_text("Guide.\n", encoding="utf-8")
            (root / "references").mkdir()
            (root / "references" / "guide.md").symlink_to(outside / "guide.md")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(rule_status(report, "S04")["severity"], "BLOCKER")
            self.assertTrue(any("escape=" in item["evidence"] for item in report["results"] if item["rule"] == "S04"))


class S06Tests(unittest.TestCase):
    def test_generic_script_name_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"scripts/utils.py": "def main():\n    return 0\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S06")["severity"], "MAJOR")

    def test_generic_function_name_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"scripts/validate_fixture.py": "def process(data):\n    return data\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S06")["severity"], "MAJOR")

    def test_descriptive_names_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `scripts/validate_fixture.py`.\n", {"scripts/validate_fixture.py": "def validate_fixture_markdown(text):\n    return text\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S06")["status"], "pass")

    def test_skip_scripts_is_not_applicable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"scripts/utils.py": "def main():\n    return 0\n"})
            result = run_validator(root, "--format", "json", "--skip-scripts")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S06")["status"], "not_applicable")


class S07Tests(unittest.TestCase):
    def test_unreferenced_script_is_advisory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"scripts/internal_helper.py": "def helper():\n    return 0\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            finding = rule_status(report, "S07")
            self.assertEqual(finding["severity"], "ADVISORY")

    def test_absolute_command_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `scripts/validate_fixture.py`.\n\n```bash\npython /usr/local/bin/tool.py\n```\n", {"scripts/validate_fixture.py": "def validate_fixture_markdown(text):\n    return text\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertTrue(has_rule_severity(report, "S07", "MAJOR"))

    def test_referenced_scripts_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `scripts/validate_fixture.py`.\n", {"scripts/validate_fixture.py": "def validate_fixture_markdown(text):\n    return text\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S07")["status"], "pass")


class S08Tests(unittest.TestCase):
    def test_nested_reference_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"references/sub/deep.md": "Deep.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S08")["severity"], "MAJOR")

    def test_unlinked_reference_is_advisory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"references/unlinked.md": "Unlinked.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S08")["severity"], "ADVISORY")

    def test_cross_reference_is_major(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"references/a.md": "See [b](b.md).\n", "references/b.md": "B.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertTrue(has_rule_severity(report, "S08", "MAJOR"))

    def test_linked_single_level_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee [guide](references/guide.md).\n", {"references/guide.md": "Guide.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S08")["status"], "pass")

    def test_fragment_link_counts_as_linked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee [guide](references/guide.md#usage).\n", {"references/guide.md": "Guide.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S08")["status"], "pass")

    def test_dot_slash_link_counts_as_linked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee [guide](./references/guide.md).\n", {"references/guide.md": "Guide.\n"})
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S08")["status"], "pass")


class S09Tests(unittest.TestCase):
    def test_evals_absent_is_not_applicable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S09")["status"], "not_applicable")

    def test_two_evals_are_major(self):
        evals = "cases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals)
            result = run_validator(root, "--format", "json", "--evals", "evals.yaml")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3)
            self.assertEqual(rule_status(report, "S09")["severity"], "MAJOR")

    def test_four_evals_with_models_pass(self):
        evals = "models:\n  - model-a\n  - model-b\n  - model-c\ncases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n  - id: C3\n    expected: three\n  - id: C4\n    expected: four\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals)
            result = run_validator(root, "--format", "json", "--evals", "evals.yaml")
            report = parse_report(result)
            self.assertEqual(result.returncode, 0, report)
            self.assertEqual(rule_status(report, "S09")["status"], "pass")

    def test_claude_model_names_are_rejected(self):
        evals = "models:\n  - claude-haiku\n  - model-b\n  - model-c\ncases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n  - id: C3\n    expected: three\n  - id: C4\n    expected: four\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals)
            result = run_validator(root, "--format", "json", "--evals", "evals.yaml")
            report = parse_report(result)
            self.assertEqual(result.returncode, 3, report)
            s09 = rule_status(report, "S09")
            self.assertEqual(s09["severity"], "MAJOR")
            self.assertIn("vendor", s09["evidence"].lower())

    def test_string_models_is_exit_2(self):
        evals = "models: model-a\ncases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n  - id: C3\n    expected: three\n  - id: C4\n    expected: four\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals)
            result = run_validator(root, "--format", "json", "--evals", "evals.yaml")
            self.assertEqual(result.returncode, 2)
            self.assertIn("validator input failed", result.stdout)

    def test_malformed_models_list_is_exit_2(self):
        evals = "models:\n  - model-a\n  - name: model-b\n    model: model-b\n  - model-c\ncases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n  - id: C3\n    expected: three\n  - id: C4\n    expected: four\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals)
            result = run_validator(root, "--format", "json", "--evals", "evals.yaml")
            self.assertEqual(result.returncode, 2)
            self.assertIn("validator input failed", result.stdout)

    def test_external_evals_with_accepted_basename_is_exit_2(self):
        evals = "models:\n  - model-a\n  - model-b\n  - model-c\ncases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n  - id: C3\n    expected: three\n  - id: C4\n    expected: four\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals)
            external = Path(folder) / "other" / "evals.yaml"
            external.parent.mkdir(parents=True, exist_ok=True)
            external.write_text("cases: []\n", encoding="utf-8")
            result = run_validator(root, "--format", "json", "--evals", str(external))
            self.assertEqual(result.returncode, 2)
            self.assertIn("validator input failed", result.stdout)

    def test_relative_subdirectory_evals_path_is_exit_2(self):
        evals = "models:\n  - model-a\n  - model-b\n  - model-c\ncases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n  - id: C3\n    expected: three\n  - id: C4\n    expected: four\n"
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), evals=evals, extra_files={"sub/evals.yaml": evals})
            result = run_validator(root, "--format", "json", "--evals", "sub/evals.yaml")
            self.assertEqual(result.returncode, 2)
            self.assertIn("validator input failed", result.stdout)

    def test_missing_evals_file_is_exit_2(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            result = run_validator(root, "--format", "json", "--evals", "missing.yaml")
            self.assertEqual(result.returncode, 2)
            self.assertIn("validator input failed", result.stdout)


class EvalSuiteTests(unittest.TestCase):
    def test_skill_eval_suite_has_eight_cases_and_three_models(self):
        suite = yaml.safe_load((REPO / "skills/skill-quality-assurance/evals.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(suite["cases"]), 8)
        self.assertEqual(len(set(suite["models"])), 3)
        self.assertIn("model-a", suite["models"])
        self.assertIn("model-b", suite["models"])
        self.assertIn("model-c", suite["models"])
        forbidden = ("claude", "haiku", "sonnet", "opus")
        self.assertFalse([model for model in suite["models"] if any(name in model.lower() for name in forbidden)])
        self.assertTrue((REPO / "skills/skill-quality-assurance/evals/rubric.md").is_file())

    def test_skill_eval_suite_passes_s09(self):
        root = REPO / "skills/skill-quality-assurance"
        result = run_validator(root, "--evals", "evals.yaml", "--format", "json")
        report = parse_report(result)
        self.assertEqual(result.returncode, 0, report)
        self.assertEqual(rule_status(report, "S09")["status"], "pass")
        self.assertEqual(report["summary"]["blockers"], 0, report["summary"])


class OutputTests(unittest.TestCase):
    def test_output_is_byte_identical_across_roots(self):
        with tempfile.TemporaryDirectory() as folder:
            root_a = Path(folder) / "a" / "fixture-skill"
            root_b = Path(folder) / "b" / "fixture-skill"
            write_skill(root_a, base_skill())
            write_skill(root_b, base_skill())
            out_a = run_validator(root_a, "--format", "json")
            out_b = run_validator(root_b, "--format", "json")
            self.assertEqual(out_a.stdout, out_b.stdout)

    def test_locations_are_relative_and_root_omitted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            report = parse_report(run_validator(root, "--format", "json"))
            self.assertNotIn("root", report)
            for result in report["results"]:
                self.assertFalse(result["location"].startswith("/"), result["location"])

    def test_summary_has_advisories(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill(), {"scripts/internal_helper.py": "def helper():\n    return 0\n"})
            report = parse_report(run_validator(root, "--format", "json"))
            self.assertEqual(report["summary"]["advisories"], 1)

    def test_fail_on_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", "---\nname: fixture-skill\ndescription: Checks fixtures.\n---\n\nBody.\n")
            self.assertEqual(run_validator(root, "--format", "json").returncode, 3)
            self.assertEqual(run_validator(root, "--format", "json", "--fail-on", "blocker").returncode, 0)
            self.assertEqual(run_validator(root, "--format", "json", "--fail-on", "minor").returncode, 1)
            self.assertEqual(run_validator(root, "--format", "json", "--fail-on", "none").returncode, 0)

    def test_json_schema_required_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            report = parse_report(run_validator(root, "--format", "json"))
            for key in ("schema_version", "validator_version", "root_name", "results", "summary", "ok", "exit_code"):
                self.assertIn(key, report)
            for result in report["results"]:
                for key in ("rule", "severity", "status", "location", "evidence", "rationale", "remediation", "verification", "applicable"):
                    self.assertIn(key, result)
                self.assertIn(result["severity"], {"BLOCKER", "MAJOR", "MINOR", "ADVISORY"})
                self.assertIn(result["status"], {"pass", "fail", "warn", "not_applicable", "error"})


class MutationTests(unittest.TestCase):
    MUTATIONS = [
        ("s01-xml", "---\nname: fixture-skill\ndescription: Use when <extract> text.\n---\n\nBody.\n", {}, "S01", "fail", "BLOCKER", 1),
        ("s01-vague", "---\nname: fixture-skill\ndescription: Checks fixtures.\n---\n\nBody.\n", {}, "S01", "fail", "MINOR", 3),
        ("s03-duplicate", None, {}, "S03", "fail", "BLOCKER", 1),
        ("s04-windows", None, {"scripts/guide.md": "Guide.\n"}, "S04", "fail", "BLOCKER", 1),
        ("s04-command", None, {}, "S04", "fail", "MAJOR", 3),
        ("s06-script", None, {"scripts/utils.py": "def main():\n    return 0\n"}, "S06", "fail", "MAJOR", 3),
        ("s07-unreferenced", None, {"scripts/internal_helper.py": "def helper():\n    return 0\n"}, "S07", "fail", "ADVISORY", 3),
        ("s08-nested", None, {"references/sub/deep.md": "Deep.\n"}, "S08", "fail", "MAJOR", 3),
        ("s09-two-evals", None, {}, "S09", "fail", "MAJOR", 3),
    ]

    def test_mutations_are_detected(self):
        for name, text, extra_files, rule, status, severity, exit_code in self.MUTATIONS:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as folder:
                root = Path(folder) / "fixture-skill"
                if text is None:
                    text = base_skill()
                    if name == "s03-duplicate":
                        text = long_skill(["Setup", "Setup", "Body"], ["Setup", "Setup", "Body"], total_lines=120).replace("- [Setup](#setup)\n- [Setup](#setup-2)", "- [Setup](#setup)")
                    if name == "s04-windows":
                        text = base_skill() + "\nSee [guide](scripts\\guide.md).\n"
                    if name == "s04-command":
                        text = base_skill() + "\n```bash\npython scripts/missing.py\n```\n"
                    if name == "s09-two-evals":
                        text = base_skill()
                        extra_files["evals.yaml"] = "cases:\n  - id: C1\n    expected: one\n  - id: C2\n    expected: two\n"
                write_skill(root, text, extra_files)
                args = ["--format", "json"]
                if "evals.yaml" in extra_files:
                    args += ["--evals", "evals.yaml"]
                result = run_validator(root, *args)
                report = parse_report(result)
                self.assertEqual(result.returncode, exit_code, name)
                finding = rule_status(report, rule)
                self.assertIsNotNone(finding, name)
                self.assertEqual(finding["status"], status, name)
                self.assertEqual(finding["severity"], severity, name)

    def test_valid_base_passes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill() + "\nSee `scripts/validate_fixture.py`.\n", {"scripts/validate_fixture.py": "def validate_fixture_markdown(text):\n    return text\n"})
            result = run_validator(root, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stdout)


class CleanRoomTests(unittest.TestCase):
    def test_clean_room_no_write_and_determinism(self):
        with tempfile.TemporaryDirectory() as folder:
            source = REPO / "skills/skill-quality-assurance"
            copies = []
            for index in range(2):
                target = Path(folder) / f"copy{index}" / "skill-quality-assurance"
                shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
                before = sorted((path.relative_to(target).as_posix(), path.stat().st_size) for path in target.rglob("*") if path.is_file())
                result = subprocess.run(
                    ["python3", "-B", str(VALIDATOR), "--skill", ".", "--self-test", "--format", "json"],
                    cwd=target,
                    capture_output=True,
                    text=True,
                )
                after = sorted((path.relative_to(target).as_posix(), path.stat().st_size) for path in target.rglob("*") if path.is_file())
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(before, after, f"files changed in copy{index}")
                copies.append(json.loads(result.stdout))
            self.assertEqual(copies[0], copies[1])


class CliInputTests(unittest.TestCase):
    def test_missing_skill_dir_is_exit_2(self):
        result = run_validator(Path("/tmp/does-not-exist-skillqa"), "--format", "json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("error", result.stdout)

    def test_skill_path_is_file_is_exit_2(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "SKILL.md"
            path.write_text(base_skill(), encoding="utf-8")
            result = run_validator(path, "--format", "json")
            self.assertEqual(result.returncode, 2)
            self.assertIn("error", result.stdout)

    def test_invalid_format_is_exit_2(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            result = run_validator(root, "--format", "yaml")
            self.assertEqual(result.returncode, 2)

    def test_non_mapping_frontmatter_is_s01_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", "---\n- a\n- b\n---\n\nBody.\n")
            result = run_validator(root, "--format", "json")
            report = parse_report(result)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(rule_status(report, "S01")["status"], "fail")

    def test_external_evals_path_is_exit_2(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_skill(Path(folder) / "fixture-skill", base_skill())
            external = Path(folder) / "external-evals.yaml"
            external.write_text("cases: []\n", encoding="utf-8")
            result = run_validator(root, "--format", "json", "--evals", str(external))
            self.assertEqual(result.returncode, 2)
            self.assertIn("error", result.stdout)


class ManifestTests(unittest.TestCase):
    def test_manifest_matches_inline_mutations(self):
        manifest = json.loads((REPO / "tests/fixtures/skill-quality-assurance/manifest.json").read_text())
        cases = {case["case"]: case for case in manifest["cases"]}
        self.assertEqual(len(cases), 9)
        self.assertEqual(len(MutationTests.MUTATIONS), 9)
        self.assertEqual(set(cases), {mutation[0] for mutation in MutationTests.MUTATIONS})
        for name, _text, _extra, rule, status, severity, exit_code in MutationTests.MUTATIONS:
            case = cases[name]
            self.assertEqual(
                (case["expected_rule"], case["expected_status"], case["expected_severity"], case["expected_exit"]),
                (rule, status, severity, exit_code),
            )

    def test_self_test_case_count_matches_docs(self):
        skill_root = REPO / "skills/skill-quality-assurance"
        result = run_validator(skill_root, "--self-test", "--format", "json")
        report = parse_report(result)
        self.assertEqual(result.returncode, 0, report)
        s05 = rule_status(report, "S05")
        self.assertEqual(s05["status"], "pass")
        self.assertEqual(len(s05["cases"]), 31)
        docs = "\n".join(
            (skill_root / name).read_text(encoding="utf-8")
            for name in (
                "SKILL.md",
                "scripts/README.md",
                "references/rules.md",
                "references/output-examples.md",
                "evals/rubric.md",
            )
        )
        for phrase in ("31 cases", "31 boundary", "cases=31", "suite has 31 cases"):
            self.assertIn(phrase, docs)


if __name__ == "__main__":
    unittest.main()
