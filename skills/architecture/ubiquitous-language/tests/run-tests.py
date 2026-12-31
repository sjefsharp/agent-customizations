#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

import yaml

TOOL = "ddd-ul-evaluation"
VERSION = "1.0.0"
HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
SCRIPTS = SKILL / "scripts"
SCHEMA = SKILL / "schemas" / "vocabulary.cue"
FIXTURES = HERE / "fixtures"
VALID_VOCAB = FIXTURES / "vocabulary-valid.yaml"


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=False)


def load_vocab(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def save_vocab(doc: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return path


def mutate(mutator: Callable[[dict], None]) -> dict:
    doc = load_vocab(VALID_VOCAB)
    mutator(doc)
    return doc


def validator_case(name: str, doc: dict, expected_code: str, require_cue: bool = True) -> dict:
    with tempfile.TemporaryDirectory(prefix="case-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(doc, tmp_path / "vocabulary.yaml")
        cmd = [sys.executable, str(SCRIPTS / "validate-vocabulary.py"), str(vocab), "--json", str(tmp_path / "report.json")]
        if require_cue:
            cmd += ["--schema", str(SCHEMA), "--require-cue"]
        result = run(cmd, cwd=tmp_path)
        report: dict[str, Any] = {}
        report_path = tmp_path / "report.json"
        if report_path.is_file():
            report = json.loads(report_path.read_text(encoding="utf-8"))
        codes = [e["code"] for e in report.get("errors_detail", [])]
        passed = result.returncode == 1 and expected_code in codes and report.get("status") == "FAIL"
        return {
            "name": name,
            "kind": "validator",
            "expected": f"FAIL with {expected_code}",
            "actual": f"exit={result.returncode} status={report.get('status')} codes={codes}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": result.stderr.strip()[:2000] or result.stdout.strip()[:2000],
        }


def valid_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="valid-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(load_vocab(VALID_VOCAB), tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "validate-vocabulary.py"), str(vocab), "--schema", str(SCHEMA), "--require-cue", "--json", str(tmp_path / "report.json")], cwd=tmp_path)
        report = json.loads((tmp_path / "report.json").read_text()) if (tmp_path / "report.json").is_file() else {}
        passed = result.returncode == 0 and report.get("status") == "PASS" and not report.get("skipped_detail")
        return {
            "name": "valid vocabulary passes with CUE",
            "kind": "validator",
            "expected": "PASS, CUE executed, no skips",
            "actual": f"exit={result.returncode} status={report.get('status')} skipped={len(report.get('skipped_detail', []))}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


def degraded_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="degraded-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(load_vocab(VALID_VOCAB), tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "validate-vocabulary.py"), str(vocab), "--no-cue"], cwd=tmp_path)

        result2 = run([sys.executable, str(SCRIPTS / "validate-vocabulary.py"), str(vocab), "--no-cue", "--json", str(tmp_path / "report.json")], cwd=tmp_path)
        report = json.loads((tmp_path / "report.json").read_text()) if (tmp_path / "report.json").is_file() else {}
        passed = result2.returncode == 0 and report.get("status") == "DEGRADED" and any(s["code"] == "CUE_SKIPPED" for s in report.get("skipped_detail", []))
        return {
            "name": "CUE skipped is DEGRADED, not PASS",
            "kind": "validator",
            "expected": "DEGRADED with CUE_SKIPPED",
            "actual": f"exit={result2.returncode} status={report.get('status')}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result2.returncode,
            "detail": (result2.stderr or result2.stdout).strip()[:2000],
        }


def exporter_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="export-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(load_vocab(VALID_VOCAB), tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        check = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path), "--check"], cwd=tmp_path)
        required = ["glossary.md", "vocabulary.json", "vale/config/vocabularies/project/accept.txt", "vale/config/vocabularies/project/reject.txt"]
        missing = [name for name in required if not (tmp_path / name).is_file()]

        ambiguous = list((tmp_path / "vale/Terminology/ambiguous").glob("*.yml")) if (tmp_path / "vale/Terminology/ambiguous").is_dir() else []
        passed = result.returncode == 0 and check.returncode == 0 and not missing and len(ambiguous) >= 1
        return {
            "name": "exporter derives artifacts and check is idempotent",
            "kind": "export",
            "expected": "artifacts written and --check passes with ambiguous rule",
            "actual": f"exit={result.returncode}/{check.returncode} missing={missing} ambiguous_rules={len(ambiguous)}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


def vale_case(name: str, doc_name: str, expect_rules: set[str], expect_errors: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="vale-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(load_vocab(VALID_VOCAB), tmp_path / "vocabulary.yaml")
        run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        docs = tmp_path / "docs"
        docs.mkdir()
        (docs / doc_name).write_text((FIXTURES / "docs" / doc_name).read_text(encoding="utf-8"), encoding="utf-8")
        ini = tmp_path / ".vale.ini"
        ini.write_text(
            "StylesPath = vale\nMinAlertLevel = suggestion\n\n[*.md]\nBasedOnStyles = Vale, Terminology\nVocab = project\n",
            encoding="utf-8",
        )
        result = run(["vale", "--config", ".vale.ini", f"docs/{doc_name}"], cwd=tmp_path)
        combined = result.stdout + result.stderr
        found = {rule for rule in expect_rules if rule in combined}

        error_lines = len(re.findall(r"\berror\b", combined, re.IGNORECASE))
        passed = result.returncode == (1 if expect_errors else 0) and found == expect_rules and error_lines >= expect_errors
        return {
            "name": f"Vale: {name}",
            "kind": "vale",
            "expected": f"exit={1 if expect_errors else 0}, rules={sorted(expect_rules)}, errors>={expect_errors}",
            "actual": f"exit={result.returncode} rules_found={sorted(found)} error_lines={error_lines}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": combined.strip()[:3000],
        }


def naming_case(name: str, file_name: str, expect_identifiers: set[str], expect_clean: bool, config: str | None = None) -> dict:
    with tempfile.TemporaryDirectory(prefix="naming-") as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / "src"
        shutil.copytree(FIXTURES / "naming", src)
        cmd = [sys.executable, str(SCRIPTS / "validate-naming.py"), str(src / file_name), "--json", str(tmp_path / "report.json")]
        if config:
            cmd += ["--config", str(shutil.copy(FIXTURES / config, tmp_path))]
        result = run(cmd, cwd=tmp_path)
        report = json.loads((tmp_path / "report.json").read_text()) if (tmp_path / "report.json").is_file() else {}
        identifiers = {item["identifier"] for item in report.get("results", [])}
        if expect_clean:
            passed = result.returncode == 0 and not identifiers
        else:
            passed = result.returncode == 1 and expect_identifiers.issubset(identifiers)
        return {
            "name": f"Naming: {name}",
            "kind": "naming",
            "expected": "clean" if expect_clean else f"findings include {sorted(expect_identifiers)}",
            "actual": f"exit={result.returncode} identifiers={sorted(identifiers)}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


def parse_error_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="parse-") as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / "src"
        src.mkdir()
        (src / "broken.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
        result = run([sys.executable, str(SCRIPTS / "validate-naming.py"), str(src)], cwd=tmp_path)
        passed = result.returncode == 2
        return {
            "name": "naming parse error fails closed (exit 2)",
            "kind": "naming",
            "expected": "exit 2",
            "actual": f"exit={result.returncode}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


DDD_SCRIPTS = SKILL.parent / "domain-driven-design" / "scripts"
CONTEXT_MAP_VALID = SKILL.parent / "domain-driven-design" / "tests" / "fixtures" / "context-map-valid.yaml"
CONTEXT_MAP_INVALID = SKILL.parent / "domain-driven-design" / "tests" / "fixtures" / "context-map-invalid.yaml"


def context_map_case(name: str, path: Path, expected_codes: set[str], expect_pass: bool) -> dict:
    with tempfile.TemporaryDirectory(prefix="cmap-") as tmp:
        project = Path(tmp)
        report_path = project / "report.json"
        source = shutil.copy(path, project)
        result = run([sys.executable, str(DDD_SCRIPTS / "validate-context-map.py"), source, "--json", str(report_path)], cwd=project)
        report = json.loads(report_path.read_text()) if report_path.is_file() else {}
        codes = {e["code"] for e in report.get("errors_detail", [])}
        passed = (result.returncode == 0 and expect_pass) if expect_pass else (result.returncode == 1 and expected_codes.issubset(codes))
        return {
            "name": name,
            "kind": "context-map",
            "expected": "PASS" if expect_pass else f"FAIL with {sorted(expected_codes)}",
            "actual": f"exit={result.returncode} status={report.get('status')} codes={sorted(codes)}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


HOOK = SKILL / "hooks" / "ddd_policy.py"


def hook_case(name: str, vocab_doc: dict | None, source_name: str | None, expected_action: str, skill_root: str | None = None, missing_skill_root: bool = False, malformed: bool = False, attempt: int = 0) -> dict:
    with tempfile.TemporaryDirectory(prefix="hook-") as tmp:
        tmp_path = Path(tmp)
        project = tmp_path / "proj"
        (project / "src").mkdir(parents=True)
        if vocab_doc is not None:
            (project / "vocabulary.yaml").write_text(yaml.safe_dump(vocab_doc, sort_keys=False), encoding="utf-8")
        source_path = None
        if source_name:
            source_path = project / "src" / source_name
            source_path.write_text((FIXTURES / "naming" / source_name).read_text(encoding="utf-8"), encoding="utf-8")
        payload = {
            "hook_event_name": "pre_verify",
            "cwd": str(project),
            "extra": {
                "coding": True,
                "attempt": attempt,
                "changed_paths": [str(source_path) if source_path else str(project / "vocabulary.yaml")],
            },
        }
        env = os.environ.copy()
        if missing_skill_root:
            skill_root = str(tmp_path / "emptyroot")
            (tmp_path / "emptyroot").mkdir()
        if skill_root:
            env["DDD_UL_SKILL_ROOT"] = skill_root
        if malformed:
            result = subprocess.run([sys.executable, str(HOOK)], input="{not json", text=True, capture_output=True, env={**env, "DDD_UL_PROJECT_ROOT": str(project)}, check=False)
        else:
            result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), text=True, capture_output=True, env={**env, "DDD_UL_PROJECT_ROOT": str(project)}, check=False)
        try:
            directive = json.loads(result.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            directive = {}
        passed = directive.get("action") == expected_action
        return {
            "name": name,
            "kind": "hook",
            "expected": expected_action,
            "actual": f"action={directive.get('action')} message={(directive.get('message') or '')[:200]}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


def redact(value: str) -> str:
    replacements = {
        str(Path(tempfile.gettempdir())): "<tmp>",
        str(SKILL): "<skill>",
        str(SKILL.parent): "<category>",
    }
    for old, new in replacements.items():
        value = value.replace(old, new)
    return value


def valid_variant_case(mutator: Callable[[dict], None], name: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="validvar-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(mutate(mutator), tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "validate-vocabulary.py"), str(vocab), "--schema", str(SCHEMA), "--require-cue", "--json", str(tmp_path / "report.json")], cwd=tmp_path)
        report = json.loads((tmp_path / "report.json").read_text()) if (tmp_path / "report.json").is_file() else {}
        codes = {e["code"] for e in report.get("errors_detail", [])}
        passed = result.returncode == 0 and report.get("status") == "PASS" and not any(c.startswith("UNRESOLVED") for c in codes)
        return {
            "name": name,
            "kind": "validator",
            "expected": "PASS with no unresolved-target errors",
            "actual": f"exit={result.returncode} status={report.get('status')} codes={sorted(codes)}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


def strict_degraded_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="strictdeg-") as tmp:
        tmp_path = Path(tmp)
        clean = {
            "version": 1,
            "contexts": [{"name": "Claims", "description": "c"}],
            "concepts": [{"id": "a.b", "term": "Claim", "definition": "A claim.", "context": "Claims", "status": "provisional"}],
        }
        vocab = save_vocab(clean, tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "validate-vocabulary.py"), str(vocab), "--schema", str(SCHEMA), "--no-cue", "--strict", "--json", str(tmp_path / "report.json")], cwd=tmp_path)
        report = json.loads((tmp_path / "report.json").read_text()) if (tmp_path / "report.json").is_file() else {}
        passed = result.returncode == 0 and report.get("status") == "DEGRADED" and any(s["code"] == "CUE_SKIPPED" for s in report.get("skipped_detail", []))
        return {
            "name": "--strict with skipped CUE is DEGRADED, not PASS",
            "kind": "validator",
            "expected": "DEGRADED with CUE_SKIPPED under --strict",
            "actual": f"exit={result.returncode} status={report.get('status')}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (result.stderr or result.stdout).strip()[:2000],
        }


def _hook_payload(project: Path, changed: list[str]) -> dict:
    return {"hook_event_name": "pre_verify", "cwd": str(project), "extra": {"coding": True, "attempt": 0, "changed_paths": changed}}


def hook_relative_case(relative: bool, expected: str, source: str = "bad.py") -> dict:
    with tempfile.TemporaryDirectory(prefix="hookrel-") as tmp:
        tmp_path = Path(tmp)
        project = tmp_path / "proj"
        (project / "src").mkdir(parents=True)
        (project / "vocabulary.yaml").write_text(yaml.safe_dump(load_vocab(VALID_VOCAB), sort_keys=False), encoding="utf-8")
        (project / "src" / source).write_text((FIXTURES / "naming" / source).read_text(encoding="utf-8"), encoding="utf-8")
        target = f"src/{source}" if relative else str(project / "src" / source)
        payload = _hook_payload(project, [target])
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), text=True, capture_output=True, cwd=project, check=False)
        try:
            directive = json.loads(result.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            directive = {}
        passed = directive.get("action") == expected
        return {
            "name": f"hook relative path ({'relative' if relative else 'absolute'}) {source} -> {expected}",
            "kind": "hook",
            "expected": expected,
            "actual": f"action={directive.get('action')}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (directive.get("message") or "")[:2000],
        }


def hook_crash_case(mode: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="hookcrash-") as tmp:
        tmp_path = Path(tmp)
        project = tmp_path / "proj"
        (project / "src").mkdir(parents=True)
        (project / "vocabulary.yaml").write_text(yaml.safe_dump(load_vocab(VALID_VOCAB), sort_keys=False), encoding="utf-8")
        (project / "src" / "good.py").write_text((FIXTURES / "naming" / "good.py").read_text(encoding="utf-8"), encoding="utf-8")
        root = tmp_path / "skill"
        (root / "scripts").mkdir(parents=True)
        (root / "schemas").mkdir(parents=True)
        shutil.copy(SCRIPTS / "validate-vocabulary.py", root / "scripts")
        shutil.copy(SCRIPTS / "project_paths.py", root / "scripts")
        shutil.copy(SCHEMA, root / "schemas" / "vocabulary.cue")
        if mode == "crash":
            (root / "scripts" / "validate-naming.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
        else:
            (root / "scripts" / "validate-naming.py").write_text(
                "import sys\nargs = sys.argv\nreport = args[args.index('--json') + 1]\nopen(report, 'w').write('{not json')\nsys.exit(0)\n",
                encoding="utf-8",
            )
        payload = _hook_payload(project, [str(project / "src" / "good.py")])
        env = os.environ.copy()
        env["DDD_UL_SKILL_ROOT"] = str(root)
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), text=True, capture_output=True, env={**env, "DDD_UL_PROJECT_ROOT": str(project)}, check=False)
        try:
            directive = json.loads(result.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            directive = {}
        passed = directive.get("action") == "continue" and "Naming validation could not execute" in directive.get("message", "")
        return {
            "name": f"hook requests correction after naming validator {mode}",
            "kind": "hook",
            "expected": "continue",
            "actual": f"action={directive.get('action')}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (directive.get("message") or "")[:2000],
        }


def hook_exceptions_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="hookexc-") as tmp:
        tmp_path = Path(tmp)
        project = tmp_path / "proj"
        (project / "src").mkdir(parents=True)
        (project / "vocabulary.yaml").write_text(yaml.safe_dump(load_vocab(VALID_VOCAB), sort_keys=False), encoding="utf-8")
        (project / "src" / "exception.py").write_text((FIXTURES / "naming" / "exception.py").read_text(encoding="utf-8"), encoding="utf-8")
        (project / "naming-exceptions.yaml").write_text((FIXTURES / "naming-exceptions.yaml").read_text(encoding="utf-8"), encoding="utf-8")
        payload = _hook_payload(project, [str(project / "src" / "exception.py")])
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), text=True, capture_output=True, cwd=project, check=False)
        try:
            directive = json.loads(result.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            directive = {}
        passed = directive.get("action") == "allow"
        return {
            "name": "hook honors project naming exceptions",
            "kind": "hook",
            "expected": "allow",
            "actual": f"action={directive.get('action')}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (directive.get("message") or "")[:2000],
        }


def exporter_collision_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="exppcol-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab({
            "version": 1,
            "contexts": [{"name": "Claims", "description": "c"}],
            "concepts": [
                {"id": "a.b", "term": "Claim Type", "definition": "t1", "context": "Claims", "status": "provisional", "ambiguous": True, "ambiguous_note": "n1"},
                {"id": "a.c", "term": "Claim-Type", "definition": "t2", "context": "Claims", "status": "provisional", "ambiguous": True, "ambiguous_note": "n2"},
                {"id": "a.d", "term": "概念", "definition": "t3", "context": "Claims", "status": "provisional", "ambiguous": True, "ambiguous_note": "n3"},
            ],
        }, tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        rules = sorted(p.name for p in (tmp_path / "vale/Terminology/ambiguous").glob("*.yml"))
        parsed = 0
        for rule in (tmp_path / "vale/Terminology/ambiguous").glob("*.yml"):
            try:
                import yaml as _yaml
                _yaml.safe_load(rule.read_text(encoding="utf-8"))
                parsed += 1
            except Exception:
                pass
        passed = result.returncode == 0 and len(rules) == 3 and len(set(rules)) == 3 and parsed == 3 and any("claim-type" in r for r in rules) and any(r.startswith("term-") for r in rules)
        return {
            "name": "exporter collision-safe ambiguous rule filenames",
            "kind": "export",
            "expected": "3 unique rules incl. claim-type pair and hashed non-Latin",
            "actual": f"exit={result.returncode} rules={rules} parsed={parsed}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": "",
        }


def exporter_escape_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="exppesc-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab({
            "version": 1,
            "contexts": [{"name": "Claims", "description": "c"}],
            "concepts": [
                {"id": "a.b", "term": "Mode", "definition": "t", "context": "Claims", "status": "provisional", "ambiguous": True, "ambiguous_note": 'Qualify as "shipping mode".'},
                {"id": "a.c", "term": "Claim-Type", "definition": "t2", "context": "Claims", "status": "provisional", "ambiguous": True, "ambiguous_note": "Apostrophe's note"},
            ],
        }, tmp_path / "vocabulary.yaml")
        result = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        check = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path), "--check"], cwd=tmp_path)
        messages = []
        ok = True
        for rule in (tmp_path / "vale/Terminology/ambiguous").glob("*.yml"):
            try:
                import yaml as _yaml
                data = _yaml.safe_load(rule.read_text(encoding="utf-8"))
                messages.append(data.get("message", ""))
            except Exception:
                ok = False
        joined = "\n".join(messages)
        passed = result.returncode == 0 and check.returncode == 0 and ok and 'Qualify as "shipping mode".' in joined and "Apostrophe's note" in joined
        return {
            "name": "exporter YAML-escapes quotes/apostrophes in ambiguous rules",
            "kind": "export",
            "expected": "rules parse and preserve quotes/apostrophes",
            "actual": f"exit={result.returncode}/{check.returncode} parsed={ok}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": "",
        }


def exporter_stale_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="exppstale-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(load_vocab(VALID_VOCAB), tmp_path / "vocabulary.yaml")
        run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        stale = tmp_path / "vale/Terminology/ambiguous/stale.yml"
        stale.write_text("extends: existence\nmessage: stale\nlevel: warning\nvocab: false\ntokens:\n  - 'stale'\n", encoding="utf-8")
        check = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path), "--check"], cwd=tmp_path)
        check_failed = check.returncode == 1 and "stale ambiguous rule" in (check.stderr + check.stdout)
        run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        stale_removed = not stale.exists()
        recheck = run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path), "--check"], cwd=tmp_path)
        passed = check_failed and stale_removed and recheck.returncode == 0
        return {
            "name": "exporter detects and prunes stale ambiguous rules",
            "kind": "export",
            "expected": "check fails on stale, write prunes, recheck passes",
            "actual": f"check_failed={check_failed} stale_removed={stale_removed} recheck_exit={recheck.returncode}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": recheck.returncode,
            "detail": "",
        }


def naming_conventions_case(file_name: str, expect_clean: bool) -> dict:
    with tempfile.TemporaryDirectory(prefix="namconv-") as tmp:
        tmp_path = Path(tmp)
        src = tmp_path / "src"
        shutil.copytree(FIXTURES / "naming", src)
        result = run([sys.executable, str(SCRIPTS / "validate-naming.py"), str(src / file_name), "--conventions", "--json", str(tmp_path / "report.json")], cwd=tmp_path)
        report = json.loads((tmp_path / "report.json").read_text()) if (tmp_path / "report.json").is_file() else {}
        identifiers = {item["identifier"] for item in report.get("results", [])}
        passed = (result.returncode == 0 and not identifiers) if expect_clean else (result.returncode == 1 and identifiers)
        return {
            "name": f"Naming conventions: {file_name} ({'clean' if expect_clean else 'findings'})",
            "kind": "naming",
            "expected": "clean" if expect_clean else "findings",
            "actual": f"exit={result.returncode} identifiers={sorted(identifiers)}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": "",
        }


def vale_shipped_case(doc_name: str, expect_errors: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="valeship-") as tmp:
        tmp_path = Path(tmp)
        vocab = save_vocab(load_vocab(VALID_VOCAB), tmp_path / "vocabulary.yaml")
        run([sys.executable, str(SCRIPTS / "export-vocabulary.py"), str(vocab), "--out", str(tmp_path)], cwd=tmp_path)
        shipped_ini = SKILL / "vale" / ".vale.ini"
        (tmp_path / "vale").mkdir(exist_ok=True)
        (tmp_path / "vale" / ".vale.ini").write_text(shipped_ini.read_text(encoding="utf-8"), encoding="utf-8")
        docs = tmp_path / "docs"
        docs.mkdir()
        (docs / doc_name).write_text((FIXTURES / "docs" / doc_name).read_text(encoding="utf-8"), encoding="utf-8")
        result = run(["vale", "--config", "vale/.vale.ini", f"docs/{doc_name}"], cwd=tmp_path)
        combined = result.stdout + result.stderr
        passed = result.returncode == (1 if expect_errors else 0)
        return {
            "name": f"Vale shipped config ({doc_name})",
            "kind": "vale",
            "expected": f"exit={1 if expect_errors else 0} with shipped vale/.vale.ini (StylesPath=.)",
            "actual": f"exit={result.returncode}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": combined.strip()[:3000],
        }


def cue_no_comments_case() -> dict:
    text = SCHEMA.read_text(encoding="utf-8")
    passed = "//" not in text and "/*" not in text
    return {
        "name": "vocabulary.cue carries no source comments",
        "kind": "source",
        "expected": "no // or /* comments in vocabulary.cue",
        "actual": "comments present" if not passed else "clean",
        "status": "PASS" if passed else "FAIL",
        "exit_code": 0,
        "detail": "",
    }


def hook_outside_root_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="hookout-") as tmp:
        tmp_path = Path(tmp)
        project = tmp_path / "proj"
        (project / "src").mkdir(parents=True)
        (project / "vocabulary.yaml").write_text(yaml.safe_dump(load_vocab(VALID_VOCAB), sort_keys=False), encoding="utf-8")
        (project / "src" / "good.py").write_text((FIXTURES / "naming" / "good.py").read_text(encoding="utf-8"), encoding="utf-8")
        outside_dir = tmp_path / "outside"
        outside_dir.mkdir()
        (outside_dir / "bad.py").write_text((FIXTURES / "naming" / "bad.py").read_text(encoding="utf-8"), encoding="utf-8")
        payload = _hook_payload(project, [str(outside_dir / "bad.py")])
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), text=True, capture_output=True, cwd=project, check=False)
        try:
            directive = json.loads(result.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            directive = {}
        passed = directive.get("action") == "continue"
        return {
            "name": "hook requests correction for changed paths outside project root",
            "kind": "hook",
            "expected": "continue",
            "actual": f"action={directive.get('action')}",
            "status": "PASS" if passed else "FAIL",
            "exit_code": result.returncode,
            "detail": (directive.get("message") or "")[:2000],
        }


def project_path_case() -> dict:
    with tempfile.TemporaryDirectory(prefix="scope-") as tmp:
        parent = Path(tmp)
        project = parent / "project"
        project.mkdir()
        outside = parent / "outside.yaml"
        outside.write_text("version: 1\n", encoding="utf-8")
        (project / "linked.yaml").symlink_to(outside)
        (project / "local.py").write_text("value = 1\n", encoding="utf-8")
        commands = [
            [str(SCRIPTS / "validate-vocabulary.py"), "linked.yaml", "--no-cue"],
            [str(SCRIPTS / "export-vocabulary.py"), "../outside.yaml"],
            [str(SCRIPTS / "validate-naming.py"), "local.py", "--config", "linked.yaml"],
            [str(SCRIPTS / "validate-naming.py"), "local.py", "--json", "../escaped.json"],
            [str(DDD_SCRIPTS / "validate-context-map.py"), "linked.yaml"],
        ]
        codes = [run([sys.executable, *args], cwd=project).returncode for args in commands]
        passed = codes == [2] * len(commands) and not (parent / "escaped.json").exists()
        return {
            "name": "validators and exporter reject paths that leave the project",
            "kind": "scope",
            "expected": "each command exits 2 with no out-of-scope output",
            "actual": str(codes),
            "status": "PASS" if passed else "FAIL",
            "exit_code": 0 if passed else 1,
            "detail": "",
        }


def main() -> int:
    cases: list[dict] = [valid_case(), degraded_case(), exporter_case()]

    cases.append(validator_case("missing definition", mutate(lambda d: d["concepts"][0].pop("definition")), "MISSING_FIELD"))
    cases.append(validator_case("duplicate concept ID", mutate(lambda d: d["concepts"][1].__setitem__("id", d["concepts"][0]["id"])), "DUPLICATE_ID"))
    cases.append(validator_case("unknown bounded context", mutate(lambda d: d["concepts"][1].__setitem__("context", "Unknown")), "UNKNOWN_CONTEXT"))
    cases.append(validator_case("duplicate term in same context", mutate(lambda d: d["concepts"][1].__setitem__("term", d["concepts"][0]["term"])), "DUPLICATE_TERM_CONTEXT"))
    cases.append(validator_case("deprecated without replacement", mutate(lambda d: d["concepts"][3].__setitem__("status", "deprecated")), "DEPRECATED_WITHOUT_REPLACEMENT"))
    cases.append(validator_case("approved without approval", mutate(lambda d: d["concepts"][0].pop("approved_by")), "APPROVAL_REQUIRED"))
    cases.append(validator_case("ambiguous without note", mutate(lambda d: d["concepts"][6].__setitem__("ambiguous_note", "")), "AMBIGUOUS_NOTE_REQUIRED"))
    cases.append(validator_case("unresolved related target", mutate(lambda d: d["concepts"][0].__setitem__("related", ["does.not.exist"])), "UNRESOLVED_RELATED"))
    cases.append(validator_case("unresolved deprecated_by", mutate(lambda d: (d["concepts"][3].__setitem__("status", "deprecated"), d["concepts"][3].__setitem__("deprecated_by", "does.not.exist"))), "UNRESOLVED_DEPRECATED_BY"))
    cases.append(validator_case("placeholder in definition", mutate(lambda d: d["concepts"][0].__setitem__("definition", "The <Term> placeholder remains.")), "PLACEHOLDER"))
    cases.append(validator_case("CUE schema violation", mutate(lambda d: d["concepts"][0].pop("context")), "CUE_VIOLATION", require_cue=True))

    cases.append(vale_case("accepted terminology is clean", "valid.md", set(), 0))
    cases.append(vale_case("deprecated term is rejected", "deprecated.md", {"Vale.project.Avoid"}, 1))
    cases.append(vale_case("ambiguous term is flagged", "ambiguous.md", {"Terminology.ambiguous.mode"}, 0))
    cases.append(vale_case("case variant is rejected", "case.md", {"Vale.project.Terms"}, 1))

    cases.append(naming_case("meaningless function/variable names are detected", "bad.py", {"data1", "result2", "processSomething", "handleData", "data123", "value1", "temp1"}, False))
    cases.append(naming_case("meaningful domain names pass", "good.py", set(), True))
    cases.append(naming_case("legitimate technical identifiers pass", "tech.py", set(), True))
    cases.append(naming_case("exceptions suppress a flagged identifier", "exception.py", set(), True, config="naming-exceptions.yaml"))
    cases.append(parse_error_case())

    cases.append(context_map_case("context map valid passes", CONTEXT_MAP_VALID, set(), True))
    cases.append(context_map_case("context map invalid references fail", CONTEXT_MAP_INVALID, {"UNKNOWN_TARGET", "DUPLICATE_RELATIONSHIP", "SELF_RELATIONSHIP", "INVALID_PATTERN"}, False))

    bad_vocab = load_vocab(VALID_VOCAB)
    bad_vocab["concepts"][1]["id"] = bad_vocab["concepts"][0]["id"]
    cases.append(hook_case("hook allows clean valid vocabulary and source", load_vocab(VALID_VOCAB), "good.py", "allow"))
    cases.append(hook_case("hook requests correction for invalid vocabulary", bad_vocab, "good.py", "continue"))
    cases.append(hook_case("hook requests correction for naming findings", load_vocab(VALID_VOCAB), "bad.py", "continue"))
    cases.append(hook_case("hook allows non-DDD project", None, None, "allow"))
    cases.append(hook_case("hook avoids repeated verification nudges", bad_vocab, "good.py", "allow", attempt=1))
    cases.append(hook_case("hook fails closed when validators are missing", load_vocab(VALID_VOCAB), "good.py", "continue", missing_skill_root=True))
    cases.append(hook_case("hook requests correction on malformed payload", load_vocab(VALID_VOCAB), "good.py", "continue", malformed=True))

    cases.append(valid_variant_case(lambda d: d["concepts"][0].__setitem__("related", ["Claim (Claims)"]), "related target with (Context) resolves"))
    cases.append(validator_case("context map term not in context", mutate(lambda d: d["concepts"][0].__setitem__("context_map", [{"term": "Ghost", "context": "Claims", "note": "x"}])), "UNRESOLVED_MAPPING"))
    cases.append(strict_degraded_case())
    cases.append(hook_relative_case(True, "continue", "bad.py"))
    cases.append(hook_relative_case(False, "continue", "bad.py"))
    cases.append(hook_relative_case(True, "allow", "good.py"))
    cases.append(hook_crash_case("crash"))
    cases.append(hook_crash_case("malformed"))
    cases.append(hook_exceptions_case())
    cases.append(exporter_collision_case())
    cases.append(exporter_escape_case())
    cases.append(exporter_stale_case())
    cases.append(naming_conventions_case("conventions_ok.py", True))
    cases.append(vale_shipped_case("valid.md", 0))
    cases.append(vale_shipped_case("deprecated.md", 1))
    cases.append(cue_no_comments_case())

    cases.append(hook_outside_root_case())
    cases.append(project_path_case())

    passed = sum(1 for case in cases if case["status"] == "PASS")
    failed = sum(1 for case in cases if case["status"] == "FAIL")
    skipped = sum(1 for case in cases if case["status"] == "SKIP")
    status = "PASS" if failed == 0 else "FAIL"
    results = {
        "tool": TOOL,
        "version": VERSION,
        "status": status,
        "summary": {"total": len(cases), "passed": passed, "failed": failed, "skipped": skipped},
        "cases": cases,
    }
    for case in cases:
        case["actual"] = redact(case["actual"])
        case["detail"] = redact(case["detail"])
    out = HERE / "results.json"
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    baseline = {
        "tool": TOOL,
        "version": VERSION,
        "status": status,
        "summary": results["summary"],
        "tool_versions": {
            "python": sys.version.split()[0],
            "cue": (run(["cue", "version"]).stdout or run(["cue", "version"]).stderr).strip().splitlines()[0] if shutil.which("cue") else "not installed",
            "vale": (run(["vale", "--version"]).stdout or run(["vale", "--version"]).stderr).strip().splitlines()[0] if shutil.which("vale") else "not installed",
        },
        "fixtures": {
            "vocabulary": str(VALID_VOCAB.relative_to(SKILL)),
            "docs": sorted(p.name for p in (FIXTURES / "docs").glob("*.md")) if (FIXTURES / "docs").is_dir() else [],
            "naming": sorted(p.name for p in (FIXTURES / "naming").glob("*")) if (FIXTURES / "naming").is_dir() else [],
        },
        "cases": [{"name": c["name"], "kind": c["kind"], "status": c["status"]} for c in cases],
    }
    (HERE / "quality-baseline.json").write_text(json.dumps(baseline, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "summary": results["summary"]}, indent=2))
    for case in cases:
        if case["status"] != "PASS":
            print(f"FAIL: {case['name']}\n  {case['actual']}\n  {case['detail'][:500]}", file=sys.stderr)
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())