#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(os.environ.get("DDD_UL_SKILL_ROOT", Path(__file__).resolve().parents[1])).resolve()
VALIDATOR = SKILL_ROOT / "scripts" / "validate-vocabulary.py"
NAMING = SKILL_ROOT / "scripts" / "validate-naming.py"
SCHEMA = SKILL_ROOT / "schemas" / "vocabulary.cue"
SOURCE_SUFFIXES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".cs",
    ".php", ".rb", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".kt", ".swift",
    ".mjs", ".cjs", ".mts", ".cts",
}


def emit(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")


def payload_input() -> dict[str, Any] | None:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        return None
    return data if isinstance(data, dict) else None


def project_root(cwd: Path, scope: Path) -> Path | None:
    for root in (cwd, *cwd.parents):
        if not root.is_relative_to(scope):
            break
        vocabulary = root / "vocabulary.yaml"
        if vocabulary.resolve().is_relative_to(root) and vocabulary.is_file():
            return root
    return None


def load_report(path: Path) -> dict[str, Any]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return report if isinstance(report, dict) else {}


def run(command: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(command, cwd=cwd, text=True, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(command, 127, "", f"could not execute {command[0]}: {exc}")


def summarize_report(report: dict[str, Any], limit: int = 12) -> str:
    lines: list[str] = []
    for item in report.get("errors_detail", [])[:limit]:
        lines.append(f"ERROR [{item.get('code')}] {item.get('message')}")
    for item in report.get("warnings_detail", [])[:limit]:
        lines.append(f"WARN  [{item.get('code')}] {item.get('message')}")
    if len(report.get("errors_detail", [])) > limit:
        lines.append(f"... {len(report['errors_detail']) - limit} more error(s)")
    if len(report.get("warnings_detail", [])) > limit:
        lines.append(f"... {len(report.get('warnings_detail', [])) - limit} more warning(s)")
    return "\n".join(lines) or "(no details)"


def main() -> None:
    data = payload_input()
    if data is None:
        emit({"action": "block", "message": "DDD/UL hook could not read its payload; validation could not execute."})
        return
    event = data.get("hook_event_name") or data.get("event")
    if event not in {None, "pre_verify", "pre-tool-use", "pre_tool_use"}:
        emit({"action": "allow"})
        return

    extra = data.get("extra") or {}
    if not extra.get("coding") and event not in {None, "pre_verify"}:
        emit({"action": "allow"})
        return

    scope = Path(os.environ.get("DDD_UL_PROJECT_ROOT", os.getcwd())).resolve()
    cwd_value = extra.get("cwd") or data.get("cwd") or scope
    try:
        cwd = (scope / cwd_value).resolve()
    except (OSError, TypeError, ValueError):
        emit({"action": "block", "message": "Vocabulary validation received an invalid working directory."})
        return
    if not cwd.is_relative_to(scope):
        emit({"action": "allow"})
        return
    root = project_root(cwd, scope)
    if root is None:
        emit({"action": "allow"})
        return

    paths: set[Path] = set()
    for item in extra.get("changed_paths") or []:
        try:
            candidate = (cwd / item).resolve()
            if not candidate.is_relative_to(root):
                raise ValueError("outside project")
        except (OSError, TypeError, ValueError):
            emit({"action": "block", "message": "Changed paths must stay inside the vocabulary project."})
            return
        if candidate.suffix.lower() in SOURCE_SUFFIXES and candidate.is_file():
            paths.add(candidate)

    vocabulary = root / "vocabulary.yaml"
    diagnostics: list[str] = []
    blocked = False
    if not VALIDATOR.is_file():
        blocked = True
        diagnostics.append("DDD validator not found; validation could not execute.")
    elif not SCHEMA.is_file():
        blocked = True
        diagnostics.append("CUE schema not found; validation could not execute.")
    else:
        with tempfile.TemporaryDirectory(prefix=".ddd-hook-", dir=root) as tmp:
            report_path = Path(tmp) / "report.json"
            command = [sys.executable, str(VALIDATOR), str(vocabulary), "--schema", str(SCHEMA), "--require-cue", "--json", str(report_path)]
            result = run(command, root, timeout=60)
            report = load_report(report_path)
            if result.returncode != 0 or report.get("status") != "PASS":
                blocked = True
                if report.get("status") == "DEGRADED":
                    diagnostics.append("Vocabulary validation DEGRADED (a required check was skipped, not PASS):\n" + summarize_report(report))
                elif not report:
                    diagnostics.append("Vocabulary validation could not execute (no report; exit " + str(result.returncode) + ").")
                else:
                    diagnostics.append("Vocabulary validation failed:\n" + summarize_report(report))

    source_files = sorted(paths)
    if source_files:
        if not NAMING.is_file():
            blocked = True
            diagnostics.append("Naming validator not found; validation could not execute.")
        else:
            config_path = next((root / name for name in ("naming-exceptions.yaml", "naming-exceptions.yml") if (root / name).is_file()), None)
            with tempfile.TemporaryDirectory(prefix=".ddd-naming-", dir=root) as tmp:
                report_path = Path(tmp) / "report.json"
                command = [sys.executable, str(NAMING), *(str(path) for path in source_files), "--json", str(report_path)]
                if config_path is not None:
                    command += ["--config", str(config_path)]
                result = run(command, root, timeout=60)
                report = load_report(report_path)
                results = report.get("results")
                if result.returncode not in {0, 1} or not isinstance(results, list) or bool(results) != (result.returncode == 1):
                    blocked = True
                    diagnostics.append("Naming validation could not execute (missing/invalid report or unexpected exit " + str(result.returncode) + ").")
                elif results:
                    blocked = True
                    lines = [f"{item['file']}:{item['line']}:{item['column']}: {item['identifier']} [{item['rule']}]: {item['message']} Suggestion: {item['suggestion']}" for item in results[:20]]
                    diagnostics.append("Naming findings:\n" + "\n".join(lines))

    if blocked:
        emit({"action": "block", "message": "DDD/UL validation blocked the change.\n" + "\n".join(diagnostics)[:6000] + "\n\nCorrect the violations (or record a justified exception) and re-run the validators."})
        return

    emit({"action": "continue", "message": "DDD/UL validation passed for changed artifact(s)."})


if __name__ == "__main__":
    main()