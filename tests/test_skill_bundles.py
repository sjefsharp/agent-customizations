import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml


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
        INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        local = profile / "skill-bundles/domain-design.yaml"
        source.write_text("skills: [discoverable]\n", encoding="utf-8")
        INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        self.assertEqual(local.read_bytes(), source.read_bytes())
        local.write_text("skills: [archi, discoverable]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "locally managed"):
            INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        self.assertEqual(local.read_text(encoding="utf-8"), "skills: [archi, discoverable]\n")
        self.assertEqual(source.read_text(encoding="utf-8"), "skills: [discoverable]\n")

    def test_gateway_alias_carries_the_skills_and_instructions(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi, discoverable]\ninstruction: Verify the recorded decision.\n", encoding="utf-8")
        self.assertEqual(INSTALLER.bundle_alias(source), {
            "type": "alias", "target": "/archi /discoverable Verify the recorded decision.",
        })

    def test_retired_bundle_is_removed_and_local_slash_collision_is_reported(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi]\n", encoding="utf-8")
        profile = self.repository / "profile"
        profile.mkdir()
        INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        installed = profile / "skill-bundles"
        (installed / "aaa.yaml").write_text("name: Domain_Design\nskills: [archi]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "uses a managed slash name"):
            INSTALLER.bundle_plan(self.bundles, profile)
        source.unlink()
        retirement = INSTALLER.bundle_plan(self.bundles, profile)
        (installed / "domain-design.yaml").write_text("skills: [archi, discoverable]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "changed during installation"):
            INSTALLER.apply_bundle_plan(profile, retirement)
        self.assertTrue((installed / "domain-design.yaml").exists())
        (installed / "domain-design.yaml").write_text("skills: [archi]\n", encoding="utf-8")
        INSTALLER.apply_bundle_plan(profile, retirement)
        self.assertFalse((installed / "domain-design.yaml").exists())
        self.assertTrue((installed / "aaa.yaml").is_file())

    def test_alias_plan_preserves_unrelated_commands_and_retires_owned_alias(self):
        profile = self.repository / "profile"
        bundles = profile / "skill-bundles"
        bundles.mkdir(parents=True)
        existing = {"type": "alias", "target": "/archi"}
        INSTALLER.write_manifest(bundles / INSTALLER.ALIASES, {"old-bundle": existing})
        (profile / "config.yaml").write_text(
            "quick_commands:\n  report: {type: exec, command: '${REPORT_ENDPOINT}'}\n"
            "  old-bundle: {type: alias, target: /archi}\n", encoding="utf-8",
        )
        self.assertEqual(INSTALLER.alias_plan(profile, {"domain-design": existing}), {
            "domain-design": (None, existing), "old-bundle": (existing, None),
        })
        self.assertEqual(INSTALLER.alias_plan(profile, {}), {"old-bundle": (existing, None)})
        (profile / "config.yaml").write_text("quick_commands.old-bundle: '${REPORT_ENDPOINT}'\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "shadows the nested quick command"):
            INSTALLER.alias_plan(profile, {})
        (profile / "config.yaml").write_text("quick_commands:\n  domain_design: {type: exec}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "uses a managed slash name"):
            INSTALLER.alias_plan(profile, {"domain-design": existing})

    def test_existing_identical_files_and_commands_do_not_become_installer_owned(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi]\n", encoding="utf-8")
        profile = self.repository / "profile"
        installed = profile / "skill-bundles"
        installed.mkdir(parents=True)
        local = installed / "domain-design.yaml"
        local.write_bytes(source.read_bytes())
        config = profile / "config.yaml"
        config.write_text("quick_commands:\n  domain-design: {type: alias, target: /archi}\n", encoding="utf-8")
        aliases = {"domain-design": INSTALLER.bundle_alias(source)}
        INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        INSTALLER.apply_alias_plan(profile, aliases, INSTALLER.alias_plan(profile, aliases))
        self.assertEqual(INSTALLER.read_manifest(installed / INSTALLER.MANIFEST), {})
        self.assertEqual(INSTALLER.read_manifest(installed / INSTALLER.ALIASES), {})
        source.unlink()
        INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        self.assertTrue(local.exists())
        self.assertEqual(INSTALLER.alias_plan(profile, {}), {})

    def test_partial_alias_failure_preserves_ownership_of_successful_writes(self):
        profile = self.repository / "profile"
        installed = profile / "skill-bundles"
        installed.mkdir(parents=True)
        aliases = {
            "domain-design": {"type": "alias", "target": "/archi"},
            "other-bundle": {"type": "alias", "target": "/discoverable"},
        }
        config = profile / "config.yaml"
        config_root = self.repository / "central-config"
        config_root.mkdir()
        config.symlink_to(config_root / "config.yaml")

        def native_update(command, **options):
            self.assertEqual(options["pass_fds"], (23,))
            if command[-2] == "quick_commands.domain-design":
                config.write_text(yaml.safe_dump({"quick_commands": {"domain-design": aliases["domain-design"]}}))
                return
            raise subprocess.TimeoutExpired(command, options["timeout"])

        with patch.object(INSTALLER.subprocess, "run", side_effect=native_update):
            with patch.object(INSTALLER, "sync_directory", wraps=INSTALLER.sync_directory) as sync:
                with self.assertRaises(subprocess.TimeoutExpired):
                    INSTALLER.apply_alias_plan(profile, aliases, INSTALLER.alias_plan(profile, aliases), lock_fd=23)
                sync.assert_any_call(config_root)
        self.assertEqual(INSTALLER.read_manifest(installed / INSTALLER.ALIASES), {"domain-design": aliases["domain-design"]})
        self.assertEqual(INSTALLER.alias_plan(profile, {}), {"domain-design": (aliases["domain-design"], None)})

    def test_receipt_write_failure_recovers_pending_bundle_and_alias(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi]\n", encoding="utf-8")
        profile = self.repository / "profile"
        profile.mkdir()
        installed = profile / "skill-bundles"
        aliases = {"domain-design": INSTALLER.bundle_alias(source)}
        write_manifest = INSTALLER.write_manifest

        def fail_receipt(path, entries):
            if INSTALLER.PENDING not in entries and entries:
                raise OSError("receipt storage unavailable")
            write_manifest(path, entries)

        with patch.object(INSTALLER, "write_manifest", side_effect=fail_receipt):
            with self.assertRaisesRegex(OSError, "receipt storage unavailable"):
                INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))

        def native_update(command, **options):
            (profile / "config.yaml").write_text(yaml.safe_dump({"quick_commands": aliases}), encoding="utf-8")

        with patch.object(INSTALLER.subprocess, "run", side_effect=native_update):
            with patch.object(INSTALLER, "write_manifest", side_effect=fail_receipt):
                with self.assertRaisesRegex(OSError, "receipt storage unavailable"):
                    INSTALLER.apply_alias_plan(profile, aliases, INSTALLER.alias_plan(profile, aliases))

        self.assertIn(INSTALLER.PENDING, INSTALLER.read_manifest(installed / INSTALLER.MANIFEST))
        self.assertIn(INSTALLER.PENDING, INSTALLER.read_manifest(installed / INSTALLER.ALIASES))
        source.unlink()
        INSTALLER.apply_bundle_plan(profile, INSTALLER.bundle_plan(self.bundles, profile))
        self.assertFalse((installed / "domain-design.yaml").exists())
        self.assertEqual(INSTALLER.alias_plan(profile, {}), {"domain-design": (aliases["domain-design"], None)})

    def test_blank_instruction_and_unrepresentable_gateway_skills(self):
        source = self.bundles / "domain-design.yaml"
        source.write_text("skills: [archi]\ninstruction:\n", encoding="utf-8")
        self.assertEqual(INSTALLER.bundle_alias(source), {"type": "alias", "target": "/archi"})
        source.write_text("skills: [architecture/archi]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "bare skill names"):
            INSTALLER.bundle_alias(source)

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
