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
        source = rel.get("source")
        target = rel.get("target")
        pattern = rel.get("pattern")
        direction = rel.get("direction")
        status = rel.get("status")
        for field, value in (("source", source), ("target", target), ("pattern", pattern), ("direction", direction), ("status", status)):
            if not isinstance(value, str) or not value.strip():
                error("MISSING_FIELD", f"{prefix} is missing non-empty {field!r}", field=field)
        if source not in context_names:
            error("UNKNOWN_SOURCE", f"{prefix}.source {source!r} is not a declared context", source=str(source))
        if target not in context_names:
            error("UNKNOWN_TARGET", f"{prefix}.target {target!r} is not a declared context", target=str(target))
        if source == target:
            error("SELF_RELATIONSHIP", f"{prefix} source and target are the same context", source=str(source))
        if pattern not in PATTERNS:
            error("INVALID_PATTERN", f"{prefix}.pattern {pattern!r} is not a supported pattern", pattern=str(pattern))
        if direction not in DIRECTIONS:
            error("INVALID_DIRECTION", f"{prefix}.direction {direction!r} is not supported", direction=str(direction))
        if status is not None and status not in STATUSES:
            error("INVALID_STATUS", f"{prefix}.status {status!r} is not supported", status=str(status))
        key = (str(source), str(target), str(pattern))
        if key in seen:
            error("DUPLICATE_RELATIONSHIP", f"{prefix} duplicates an existing relationship", source=str(source), target=str(target), pattern=str(pattern))
        seen.add(key)
        if not isinstance(rel.get("mechanism"), str) or not rel.get("mechanism", "").strip():
            error("MISSING_FIELD", f"{prefix} is missing non-empty 'mechanism'", field="mechanism")
        if not isinstance(rel.get("owner"), str) or not rel.get("owner", "").strip():
            error("MISSING_FIELD", f"{prefix} is missing non-empty 'owner'", field="owner")
        if pattern == "shared-kernel":
            warn("SHARED_KERNEL_COUPLING", f"{prefix} uses a shared kernel; record coordinated-change ownership and stability", index=str(index))

    return errors, warnings, len(context_names)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a DDD context map.")
    parser.add_argument("map", type=Path)
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()
    try:
        data = yaml.safe_load(args.map.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR: map not found: {args.map}", file=sys.stderr)
        return 2
    except yaml.YAMLError as exc:
        print(f"ERROR: invalid YAML in {args.map}: {exc}", file=sys.stderr)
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
    if args.json:
        args.json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())