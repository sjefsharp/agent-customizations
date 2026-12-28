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


def project_root(paths: list[Path], fallback: Path) -> Path | None:
    starts = [fallback, *paths]
    seen: set[Path] = set()
    for start in starts:
        current = start.resolve() if start.is_dir() else start.resolve().parent
        while current and current not in seen:
            seen.add(current)
            if (current / "vocabulary.yaml").is_file():
                return current
            if current.parent == current:
                break
            current = current.parent
    return None


def existing_files(paths: list[Path]) -> list[Path]:
    result: list[Path] = []
    for path in paths:
        try:
            candidate = path.resolve()
        except OSError:
            continue
        if candidate.is_file() and candidate not in result:
            result.append(candidate)
    return result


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


def main() -> int:
    data = payload_input()
    if data is None:
        emit({"action": "block", "message": "DDD/UL hook could not read its payload; validation could not execute."})
        return 0
    event = data.get("hook_event_name") or data.get("event")
    if event not in {None, "pre_verify", "pre-tool-use", "pre_tool_use"}:
        emit({"action": "allow"})
        return 0

    extra = data.get("extra") or {}
    if not extra.get("coding") and event not in {None, "pre_verify"}:
        emit({"action": "allow"})
        return 0

    cwd_value = extra.get("cwd") or data.get("cwd") or os.getcwd()
    try:
        cwd = Path(cwd_value).resolve()
    except OSError:
        cwd = Path.cwd()

    raw_paths = extra.get("changed_paths") or []
    paths: list[Path] = []
    for item in raw_paths:
        try:
            candidate = Path(str(item))
            if not candidate.is_absolute():
                candidate = cwd / candidate
            paths.append(candidate.resolve())
        except (OSError, ValueError):
            continue
    files = existing_files(paths)
    root = project_root(paths, cwd)
    if root is None:
        emit({"action": "allow"})
        return 0

    vocabulary = root / "vocabulary.yaml"
    if not vocabulary.is_file():
        emit({"action": "allow"})
        return 0

    diagnostics: list[str] = []
    blocked = False
    outside = [path for path in paths if not path.is_relative_to(root)]
    if outside:
        blocked = True
        diagnostics.append("Changed path(s) outside the project root are not validated: " + ", ".join(str(path) for path in outside[:5]))
    files = [path for path in files if path.is_relative_to(root)]

    if not VALIDATOR.is_file():
        blocked = True
        diagnostics.append("DDD validator not found; validation could not execute.")
    elif not SCHEMA.is_file():
        blocked = True
        diagnostics.append("CUE schema not found; validation could not execute.")
    else:
        with tempfile.TemporaryDirectory(prefix="ddd-hook-") as tmp:
            report_path = Path(tmp) / "report.json"
            command = [sys.executable, str(VALIDATOR), str(vocabulary), "--schema", str(SCHEMA), "--require-cue", "--json", str(report_path)]
            result = run(command, root, timeout=60)
            report: dict[str, Any] = {}
            if report_path.is_file():
                try:
                    report = json.loads(report_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    report = {}
            if result.returncode != 0 or report.get("status") != "PASS":
                blocked = True
                if report.get("status") == "DEGRADED":
                    diagnostics.append("Vocabulary validation DEGRADED (a required check was skipped, not PASS):\n" + summarize_report(report))
                elif not report:
                    diagnostics.append("Vocabulary validation could not execute (no report; exit " + str(result.returncode) + "):\n" + (result.stderr or result.stdout).strip()[:2000])
                else:
                    diagnostics.append("Vocabulary validation failed:\n" + summarize_report(report))

    source_files = [path for path in files if path.suffix.lower() in SOURCE_SUFFIXES and path.is_relative_to(root)]
    if source_files:
        if not NAMING.is_file():
            blocked = True
            diagnostics.append("Naming validator not found; validation could not execute.")
        else:
            config_path = next((root / name for name in ("naming-exceptions.yaml", "naming-exceptions.yml") if (root / name).is_file()), None)
            with tempfile.TemporaryDirectory(prefix="ddd-naming-") as tmp:
                report_path = Path(tmp) / "report.json"
                command = [sys.executable, str(NAMING), *(str(path) for path in source_files), "--json", str(report_path)]
                if config_path is not None:
                    command += ["--config", str(config_path)]
                result = run(command, root, timeout=60)
                report: dict[str, Any] = {}
                if report_path.is_file():
                    try:
                        report = json.loads(report_path.read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError):
                        report = {}
                results = report.get("results") or []
                if result.returncode == 2 or (result.returncode != 0 and not report) or not report:
                    blocked = True
                    diagnostics.append("Naming validation could not execute (missing/invalid report or unexpected exit " + str(result.returncode) + "):\n" + (result.stderr or result.stdout).strip()[:2000])
                elif results:
                    blocked = True
                    lines = [f"{item['file']}:{item['line']}:{item['column']}: {item['identifier']} [{item['rule']}]: {item['message']} Suggestion: {item['suggestion']}" for item in results[:20]]
                    diagnostics.append("Naming findings:\n" + "\n".join(lines))

    if blocked:
        emit({"action": "block", "message": "DDD/UL validation blocked the change.\n" + "\n".join(diagnostics)[:6000] + "\n\nCorrect the violations (or record a justified exception) and re-run the validators."})
        return 0

    message = "DDD/UL validation passed for changed artifact(s)."
    if diagnostics:
        message += " " + " ".join(diagnostics)
    emit({"action": "continue", "message": message})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())