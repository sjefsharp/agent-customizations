import importlib.util
import tempfile
import unittest
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("skill_bundle_validator", REPOSITORY / "tools/validate-skill-bundles.py")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)
INSTALL_SPEC = importlib.util.spec_from_file_location("skill_bundle_installer", REPOSITORY / "tools/install-skill-bundles.py")
INSTALLER = importlib.util.module_from_spec(INSTALL_SPEC)
INSTALL_SPEC.loader.exec_module(INSTALLER)


class SkillBundleValidationTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repository = Path(scratch.name)
        self.bundles = self.repository / "skill-bundles"
        self.bundles.mkdir()
        tools = self.repository / "tools"
        tools.mkdir()
        (tools / "hermes-reserved-commands.txt").write_text("bundles\nreset\n", encoding="utf-8")
        self.write_skill("architecture/archi", "archi")
        self.write_skill("architecture/archi/references/sample", "sample")
        self.write_skill("scripts/discoverable", "discoverable")

    def write_skill(self, relative, name):
        directory = self.repository / "skills" / relative
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Test skill.\n---\nUse this for testing.\n", encoding="utf-8"
        )

    def check_bundle(self, name, contents):
        (self.bundles / f"{name}.yaml").write_text(contents, encoding="utf-8")
        return list(VALIDATOR.validate_bundles(self.repository))

    def test_installer_updates_managed_copies_and_preserves_a_profile_edit(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi]\n", encoding="utf-8")
        profile = self.repository / "profile"
        profile.mkdir()
        INSTALLER.install_bundles(self.bundles, profile)
        local = profile / "skill-bundles/domain-design.yaml"
        source.write_text("skills: [discoverable]\n", encoding="utf-8")
        INSTALLER.install_bundles(self.bundles, profile)
        self.assertEqual(local.read_bytes(), source.read_bytes())
        local.write_text("skills: [archi, discoverable]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "locally managed"):
            INSTALLER.install_bundles(self.bundles, profile)
        self.assertEqual(local.read_text(encoding="utf-8"), "skills: [archi, discoverable]\n")
        self.assertEqual(source.read_text(encoding="utf-8"), "skills: [discoverable]\n")

    def test_gateway_alias_carries_the_skills_and_instructions(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi, discoverable]\ninstruction: Verify the recorded decision.\n", encoding="utf-8")
        self.assertEqual(INSTALLER.bundle_alias(source), {
            "type": "alias", "target": "/archi /discoverable Verify the recorded decision.",
        })

    def test_duplicates_in_yaml_are_rejected(self):
        issues = self.check_bundle("architecture-work", "skills: [archi]\nskills: [discoverable]\n")
        self.assertIn("duplicate bundle key 'skills'", issues[0])

    def test_builtin_names_and_aliases_are_reserved(self):
        for slug in ("bundles", "reset"):
            with self.subTest(slug=slug):
                issues = self.check_bundle(slug, "skills: [archi]\n")
                self.assertTrue(any(f"{slug}.yaml: the bundle command collides" in issue for issue in issues))

    def test_support_manifests_are_excluded_but_top_level_categories_work(self):
        issues = self.check_bundle("architecture-work", "skills: [scripts/discoverable, architecture/archi/references/sample]\n")
        self.assertEqual(issues, ["architecture-work.yaml: skill 'architecture/archi/references/sample' is missing from the repository."])

    def test_package_path_and_bare_name_are_the_same_member(self):
        issues = self.check_bundle("architecture-work", "skills: [archi, architecture/archi]\n")
        self.assertEqual(issues, ["architecture-work.yaml: 'architecture/archi' repeats the skill package 'architecture/archi'."])
