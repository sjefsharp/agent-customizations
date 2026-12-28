#!/usr/bin/env python3

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

TOOL = "validate-naming.py"
VERSION = "1.0.0"

DEFAULT_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".cs",
    ".php", ".rb", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".kt", ".swift",
}

IGNORED_DIR_PARTS = {
    "node_modules", "vendor", "generated", "dist", "build", "target",
    ".git", ".venv", "venv", "__pycache__",
}
TEST_PARTS = {"test", "tests", "spec", "specs", "testing"}

GENERIC_NUMBERS = r"(?:task|data|function|process|step|item|value|result|temp|output|input|element|record)"
RULES = {
    "generic_numbered": re.compile(rf"^(?:{GENERIC_NUMBERS})\d+$", re.IGNORECASE),
    "generic_verb": re.compile(
        r"^(?:do|process|handle|manage|run|execute|work|perform)(?:something|stuff|data|it|thing|thingy|somethingElse)?$",
        re.IGNORECASE,
    ),
    "placeholder": re.compile(r"^(?:foo|bar|baz|qux)$", re.IGNORECASE),
}
ALLOWED_SINGLE_LETTERS = {"i", "j", "x", "y", "n"}
COMMON_METHODS = {

    "gethttp", "posthttp", "puthttp", "deletehttp", "fetch", "render",
    "handlerequest", "handleresponse", "parsejson", "tojson", "fromjson",
}


@dataclass
class Finding:
    file: str
    line: int
    column: int
    identifier: str
    rule: str
    message: str
    suggestion: str
    language: str


def _load_config(path: Path | None) -> dict:
    if path is None:
        return {}
    import yaml

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("exceptions config must be a mapping")
    return data


def _is_ignored(path: Path, root: Path, include_tests: bool, config: dict) -> bool:
    parts = set(path.relative_to(root).parts) if path.is_relative_to(root) else set(path.parts)
    if parts & IGNORED_DIR_PARTS:
        return True
    if not include_tests and parts & TEST_PARTS:
        return True
    patterns = config.get("ignore_paths") or []
    for pattern in patterns:
        if path.match(str(pattern)) or path.match(pattern):
            return True
    return False


def _allowed(identifier: str, config: dict) -> bool:
    lowered = identifier.casefold()
    if lowered in COMMON_METHODS:
        return True
    for entry in config.get("allow") or []:
        if not isinstance(entry, dict):
            continue
        pattern = entry.get("pattern")
        symbol = entry.get("symbol")
        if symbol and identifier == symbol:
            return True
        if pattern and re.fullmatch(pattern, identifier, re.IGNORECASE):
            return True
    return False


def _evaluate(identifier: str, language: str, config: dict, strict_single: bool) -> list[tuple[str, str, str]]:
    findings: list[tuple[str, str, str]] = []
    if _allowed(identifier, config):
        return findings
    for rule, pattern in RULES.items():
        if pattern.fullmatch(identifier):
            suggestions = {
                "generic_numbered": "Replace the numbered placeholder with a domain term.",
                "generic_verb": "Use a specific domain verb and object.",
                "placeholder": "Replace the placeholder with a descriptive name.",
            }[rule]
            findings.append((rule, "Identifier is a generic/numbered/placeholder value.", suggestions))
            return findings
    if len(identifier) == 1 and not strict_single:
        if identifier.casefold() in ALLOWED_SINGLE_LETTERS:
            return findings
    if len(identifier) == 1 and strict_single and identifier.casefold() not in ALLOWED_SINGLE_LETTERS:
        findings.append(("single_letter", "Single-letter identifier is not allowed by policy.", "Use a descriptive name or an allowed loop/math convention."))
    return findings


def _python_findings(path: Path, root: Path, config: dict, strict_single: bool) -> list[Finding]:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (SyntaxError, UnicodeDecodeError) as exc:
        raise RuntimeError(f"cannot parse Python file {path}: {exc}") from exc

    findings: list[Finding] = []

    def add(node: ast.AST, identifier: str, lineno: int, col: int) -> None:
        for rule, message, suggestion in _evaluate(identifier, "python", config, strict_single):
            findings.append(Finding(str(path.relative_to(root)), lineno, col, identifier, rule, message, suggestion, "python"))

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            add(node, node.name, node.lineno, getattr(node, "col_offset", 0) + 1)
        elif isinstance(node, ast.arg) and node.arg:
            add(node, node.arg, node.lineno, getattr(node, "col_offset", 0) + 1)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            add(node, node.id, node.lineno, getattr(node, "col_offset", 0) + 1)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and isinstance(getattr(node, "parent", None), ast.Assign):

            pass
    return findings


def _lexical_findings(path: Path, root: Path, config: dict, strict_single: bool) -> list[Finding]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[Finding] = []
    patterns = [
        (re.compile(r"^\s*(?:def|function|fn|func|sub|method)\s+([A-Za-z_$][\w$]*)", re.MULTILINE), "definition"),
        (re.compile(r"^\s*(?:class|interface|struct|enum|trait)\s+([A-Za-z_$][\w$]*)", re.MULTILINE), "definition"),
        (re.compile(r"^\s*(?:const|let|var|val|def)\s+([A-Za-z_$][\w$]*)\s*=", re.MULTILINE), "variable"),
        (re.compile(r"^\s*([A-Za-z_$][\w$]*)\s*:\s*(?:string|number|int|bool|boolean|any|unknown)\s*=", re.MULTILINE), "variable"),
    ]
    for pattern, kind in patterns:
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            identifier = match.group(1)
            for rule, message, suggestion in _evaluate(identifier, path.suffix.lstrip("."), config, strict_single):
                findings.append(Finding(str(path.relative_to(root)), line, match.start(1) - text.rfind("\n", 0, match.start()) - 1, identifier, rule, message, suggestion, path.suffix.lstrip(".")))
    return findings


def _snake_case(name: str) -> bool:
    return re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", name) is not None


def _pascal_case(name: str) -> bool:
    return re.fullmatch(r"[A-Z][A-Za-z0-9]*", name) is not None


def _python_convention_findings(path: Path, root: Path, tree: ast.AST, config: dict) -> list[Finding]:
    findings: list[Finding] = []

    def add(node: ast.AST, identifier: str, rule: str, message: str, suggestion: str) -> None:
        if _allowed(identifier, config):
            return
        findings.append(Finding(
            str(path.relative_to(root)), node.lineno, getattr(node, "col_offset", 0) + 1,
            identifier, rule, message, suggestion, "python",
        ))

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not _snake_case(node.name):
                add(node, node.name, "convention", "Function/method name is not snake_case.", "Use snake_case or a recorded exception.")
        elif isinstance(node, ast.ClassDef):
            if not _pascal_case(node.name):
                add(node, node.name, "convention", "Class name is not PascalCase.", "Use PascalCase or a recorded exception.")
        elif isinstance(node, ast.arg) and node.arg and node.arg not in {"self", "cls"}:
            if not _snake_case(node.arg):
                add(node, node.arg, "convention", "Argument/variable name is not snake_case.", "Use snake_case or a recorded exception.")
    return findings


def _iter_files(paths: Iterable[Path], root: Path, extensions: set[str], include_tests: bool, config: dict) -> Iterable[Path]:
    seen: set[Path] = set()
    for raw in paths:
        path = raw.resolve()
        if path.is_dir():
            candidates = sorted(p for p in path.rglob("*") if p.is_file() and p.suffix in extensions)
        elif path.is_file():
            candidates = [path]
        else:
            continue
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            if _is_ignored(candidate, root, include_tests, config):
                continue
            yield candidate


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect weak/meaningless identifiers in scoped source files.")
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--config", type=Path, default=None, help="exceptions/ignore YAML config")
    parser.add_argument("--extensions", default=",py,js,jsx,ts,tsx,java,go,rs,cs,php,rb,cpp,cc,cxx,c,h,hpp,kt,swift")
    parser.add_argument("--include-tests", action="store_true", help="include test/spec files")
    parser.add_argument("--strict-single-letter", action="store_true", help="flag single letters outside allowed loop/math conventions")
    parser.add_argument("--conventions", action="store_true", help="also report basic Python convention violations (warnings only)")
    parser.add_argument("--json", type=Path, default=None, help="write a machine-readable report")
    args = parser.parse_args()

    try:
        config = _load_config(args.config)
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot read config: {exc}", file=sys.stderr)
        return 2

    extensions = {("." + item.strip().lstrip(".")) for item in args.extensions.split(",") if item.strip()}
    root = Path.cwd()
    files = list(_iter_files(args.paths, root, extensions, args.include_tests, config))
    findings: list[Finding] = []
    parse_errors: list[str] = []
    unsupported: set[str] = set()

    for path in files:
        language = path.suffix.lstrip(".")
        if language == "py":
            try:
                findings.extend(_python_findings(path, root, config, args.strict_single_letter))
            except RuntimeError as exc:
                parse_errors.append(str(exc))
        elif language in {"js", "jsx", "ts", "tsx", "java", "go", "rs", "cs", "php", "rb", "cpp", "cc", "cxx", "c", "h", "hpp", "kt", "swift"}:
            findings.extend(_lexical_findings(path, root, config, args.strict_single_letter))
        else:
            unsupported.add(language)


    if args.conventions:
        for path in files:
            if path.suffix != ".py":
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except (SyntaxError, UnicodeDecodeError):
                continue
            findings.extend(_python_convention_findings(path, root, tree, config))

    for finding in findings:
        print(f"{finding.file}:{finding.line}:{finding.column}: {finding.identifier}: [{finding.rule}] {finding.message} Suggestion: {finding.suggestion}")
    if parse_errors:
        for item in parse_errors:
            print(f"ERROR: {item}", file=sys.stderr)
    if unsupported:
        print(f"NOTE: scanned with lexical limitations for extensions: {', '.join(sorted(unsupported))}", file=sys.stderr)

    summary = {
        "tool": TOOL,
        "version": VERSION,
        "files": len(files),
        "findings": len(findings),
        "parse_errors": len(parse_errors),
        "unsupported_extensions": sorted(unsupported),
        "results": [asdict(item) for item in findings],
    }
    if args.json:
        args.json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"{TOOL} {VERSION}: {len(findings)} finding(s) in {len(files)} file(s), {len(parse_errors)} parse error(s)")

    if parse_errors:
        return 2
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())