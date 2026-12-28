#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

TOOL = "validate-context-map.py"
VERSION = "1.0.0"
PATTERNS = {
    "shared-kernel", "customer-supplier", "conformist", "anticorruption-layer",
    "published-language", "separate-ways", "partner", "other",
}
DIRECTIONS = {"upstream-to-downstream", "downstream-to-upstream", "mutual"}
STATUSES = {"proposed", "approved", "deprecated"}


PLACEHOLDER_VALUES = {"tbd", "none", "n/a", "na", "-", "unknown", "todo", "placeholder"}

def _trim(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    return str(value).strip() if value is not None else ""

KNOWN_DIRECTIONS = {
    "shared-kernel": "mutual",
    "partner": "mutual",
    "separate-ways": "mutual",
    "customer-supplier": "upstream-to-downstream",
    "conformist": "upstream-to-downstream",
    "anticorruption-layer": "upstream-to-downstream",
    "published-language": "upstream-to-downstream",
}

def validate(data: Any) -> tuple[list[dict], list[dict], int]:
    errors: list[dict] = []
    warnings: list[dict] = []

    def error(code: str, message: str, **details: str) -> None:
        item = {"code": code, "message": message}
        item.update(details)
        errors.append(item)

    def warn(code: str, message: str, **details: str) -> None:
        item = {"code": code, "message": message}
        item.update(details)
        warnings.append(item)

    if not isinstance(data, dict):
        return [{"code": "INVALID_ROOT", "message": "root must be a mapping"}], [], 0

    version = data.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        error("INVALID_VERSION", "'version' must be an integer >= 1")

    contexts = data.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        error("INVALID_CONTEXTS", "'contexts' must be a non-empty list")
        context_names: set[str] = set()
    else:
        context_names = set()
        for index, entry in enumerate(contexts):
            if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not entry["name"].strip():
                error("INVALID_CONTEXT", f"contexts[{index}] must be an object with a non-empty 'name'")
                continue
            name = entry["name"].strip()
            if name in context_names:
                error("DUPLICATE_CONTEXT", f"context {name!r} is duplicated", name=name)
            context_names.add(name)

    relationships = data.get("relationships")
    if not isinstance(relationships, list):
        error("INVALID_RELATIONSHIPS", "'relationships' must be a list")
        relationships = []

    seen: set[tuple[str, str, str]] = set()
    for index, rel in enumerate(relationships):
        prefix = f"relationships[{index}]"
        if not isinstance(rel, dict):
            error("INVALID_RELATIONSHIP", f"{prefix} must be a mapping")
            continue
        source = _trim(rel.get("source"))
        target = _trim(rel.get("target"))
        pattern = _trim(rel.get("pattern"))
        direction = _trim(rel.get("direction"))
        status = _trim(rel.get("status"))
        mechanism = _trim(rel.get("mechanism"))
        owner = _trim(rel.get("owner"))
        pattern_note = _trim(rel.get("pattern_note"))
        for field, value in (("source", rel.get("source")), ("target", rel.get("target")), ("pattern", rel.get("pattern")), ("direction", rel.get("direction")), ("status", rel.get("status")), ("mechanism", rel.get("mechanism")), ("owner", rel.get("owner"))):
            if not isinstance(value, str) or not str(value).strip():
                error("MISSING_FIELD", f"{prefix} is missing non-empty {field!r}", field=field)
                continue
            if str(value).strip().casefold() in PLACEHOLDER_VALUES:
                error("PLACEHOLDER_FIELD", f"{prefix}.{field} contains a placeholder value", field=field, value=str(value))
        if source not in context_names:
            error("UNKNOWN_SOURCE", f"{prefix}.source {rel.get('source')!r} is not a declared context", source=str(rel.get("source")))
        if target not in context_names:
            error("UNKNOWN_TARGET", f"{prefix}.target {rel.get('target')!r} is not a declared context", target=str(rel.get("target")))
        if source == target:
            error("SELF_RELATIONSHIP", f"{prefix} source and target are the same context", source=source)
        if pattern not in PATTERNS:
            error("INVALID_PATTERN", f"{prefix}.pattern {rel.get('pattern')!r} is not a supported pattern", pattern=str(rel.get("pattern")))
        elif pattern == "other" and not pattern_note:
            error("MISSING_FIELD", f"{prefix} pattern 'other' requires a non-empty 'pattern_note'", field="pattern_note")
        if direction not in DIRECTIONS:
            error("INVALID_DIRECTION", f"{prefix}.direction {rel.get('direction')!r} is not supported", direction=str(rel.get("direction")))
        elif pattern in KNOWN_DIRECTIONS and direction != KNOWN_DIRECTIONS[pattern]:
            warn("PATTERN_DIRECTION_MISMATCH", f"{prefix} pattern '{pattern}' normally pairs with direction '{KNOWN_DIRECTIONS[pattern]}'; confirm the direction is intentional", index=str(index))
        if status is not None and status not in STATUSES:
            error("INVALID_STATUS", f"{prefix}.status {rel.get('status')!r} is not supported", status=str(rel.get("status")))
        key = (source, target, pattern)
        if key in seen:
            error("DUPLICATE_RELATIONSHIP", f"{prefix} duplicates an existing relationship", source=source, target=target, pattern=pattern)
        seen.add(key)
        if pattern == "shared-kernel":
            warn("SHARED_KERNEL_COUPLING", f"{prefix} uses a shared kernel; record coordinated-change ownership and stability", index=str(index))

    context_with_relationships: set[str] = set()
    for rel in relationships:
        if isinstance(rel, dict):
            context_with_relationships.add(_trim(rel.get("source")))
            context_with_relationships.add(_trim(rel.get("target")))
    for context in contexts or []:
        if isinstance(context, dict) and _trim(context.get("name")) and _trim(context.get("name")) not in context_with_relationships:
            warn("CONTEXT_ORPHAN", f"context {_trim(context.get('name'))!r} has no relationships; confirm it is intentional", context=_trim(context.get("name")))

    return errors, warnings, len(context_names)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a DDD context map.")
    parser.add_argument("map", type=Path)
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()
    try:
        root = Path.cwd().resolve()
        source = (root / args.map).resolve()
        output = (root / args.json).resolve() if args.json else None
        if not source.is_relative_to(root) or (output is not None and not output.is_relative_to(root)):
            raise ValueError("map and report must stay inside the project directory")
        if source.suffix.lower() not in {".yaml", ".yml"} or not source.is_file():
            raise ValueError("expected a regular project YAML file")
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"ERROR: cannot read context map: {exc}", file=sys.stderr)
        return 2

    errors, warnings, context_count = validate(data)
    status = "PASS" if not errors else "FAIL"
    summary = {
        "tool": TOOL,
        "version": VERSION,
        "status": status,
        "contexts": context_count,
        "relationships": len(data.get("relationships") or []) if isinstance(data, dict) else 0,
        "errors": len(errors),
        "warnings": len(warnings),
        "errors_detail": errors,
        "warnings_detail": warnings,
    }
    for item in errors:
        print(f"ERROR [{item['code']}] {item['message']}", file=sys.stderr)
    for item in warnings:
        print(f"WARN  [{item['code']}] {item['message']}", file=sys.stderr)
    print(f"{TOOL} {VERSION}: {status} ({summary['contexts']} context(s), {summary['relationships']} relationship(s))")
    if output is not None:
        output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())