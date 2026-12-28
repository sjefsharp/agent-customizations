#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from project_paths import project_path, read_yaml

TOOL = "validate-vocabulary.py"
VERSION = "1.0.0"
REQUIRED_FIELDS = ("id", "term", "definition", "context", "status")
STATUSES = {"approved", "provisional", "deprecated"}
CONTEXT_SHARED = "Cross-context"
ID_RE = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*)+$")
PLACEHOLDER_RE = re.compile(r"<[^>\n]*>|\b(?:TODO|TBD|FIXME)\b|\[[A-Z][A-Z0-9 _-]{2,}\]")
STRING_FIELDS = (
    "id", "term", "definition", "context", "status", "deprecated_by",
    "source", "provenance", "approved_by", "approved_at", "ambiguous_note",
)


class Report:
    def __init__(self) -> None:
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []
        self.skipped: list[dict[str, str]] = []

    def error(self, code: str, message: str, **details: str) -> None:
        item = {"code": code, "message": message}
        item.update(details)
        self.errors.append(item)

    def warn(self, code: str, message: str, **details: str) -> None:
        item = {"code": code, "message": message}
        item.update(details)
        self.warnings.append(item)

    def skip(self, code: str, message: str, **details: str) -> None:
        item = {"code": code, "message": message}
        item.update(details)
        self.skipped.append(item)

    @property
    def ok(self) -> bool:
        return not self.errors


def _is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_string_field(report: Report, concept: dict, index: int, field: str) -> str | None:
    value = concept.get(field)
    if field not in concept or value is None:
        report.error("MISSING_FIELD", f"concept at index {index} is missing required field {field!r}", index=str(index))
        return None
    if not _is_non_empty_string(value):
        report.error("EMPTY_FIELD", f"concept at index {index} field {field!r} must be a non-empty string", index=str(index))
        return None
    if PLACEHOLDER_RE.search(value):
        report.error("PLACEHOLDER", f"concept at index {index} field {field!r} contains an unresolved placeholder", index=str(index), field=field)
        return None
    return value


def _as_string_list(report: Report, concept: dict, index: int, field: str, required: bool = False) -> list[str]:
    value = concept.get(field)
    if value is None:
        if required:
            report.error("MISSING_FIELD", f"concept at index {index} is missing {field!r}", index=str(index))
        return []
    if not isinstance(value, list):
        report.error("INVALID_TYPE", f"concept at index {index} field {field!r} must be a list", index=str(index), field=field)
        return []
    result: list[str] = []
    for item_index, item in enumerate(value):
        if not _is_non_empty_string(item):
            report.error("INVALID_ITEM", f"concept at index {index} field {field!r} item {item_index} must be a non-empty string", index=str(index), field=field)
            continue
        if PLACEHOLDER_RE.search(item):
            report.error("PLACEHOLDER", f"concept at index {index} field {field!r} item {item_index} contains an unresolved placeholder", index=str(index), field=field)
        result.append(item)
    return result


def _optional_string(concept: dict, field: str) -> str | None:
    value = concept.get(field)
    return value if _is_non_empty_string(value) else None


def _context_set(data: dict, report: Report) -> set[str]:
    contexts = data.get("contexts")
    allowed: set[str] = set()
    if contexts is None:
        report.warn("NO_CONTEXTS", "no 'contexts' list; only 'Cross-context' is accepted")
        allowed.add(CONTEXT_SHARED)
        return allowed
    if not isinstance(contexts, list):
        report.error("INVALID_TYPE", "'contexts' must be a list")
        allowed.add(CONTEXT_SHARED)
        return allowed
    seen: set[str] = set()
    for index, entry in enumerate(contexts):
        if not isinstance(entry, dict) or not _is_non_empty_string(entry.get("name")):
            report.error("INVALID_CONTEXT", f"contexts[{index}] must be an object with a non-empty 'name'")
            continue
        name = entry["name"].strip()
        if name in seen:
            report.error("DUPLICATE_CONTEXT", f"context {name!r} is duplicated", name=name)
        seen.add(name)
        allowed.add(name)
    allowed.add(CONTEXT_SHARED)
    return allowed


def _split_target_ref(target: str) -> tuple[str, str] | None:
    text = target.strip()
    if not text.endswith(")"):
        return None
    best = -1
    best_marker = ""
    for marker in (" (@ ", " ("):
        pos = text.rfind(marker)
        if pos > best:
            best = pos
            best_marker = marker
    if best < 0:
        return None
    term = text[:best].strip()
    context = text[best + len(best_marker):]
    if context.endswith(")"):
        context = context[:-1]
    if not term or not context:
        return None
    return term, context


def _resolve_target(data: dict, target: str, contexts: set[str]) -> str | None:
    if not isinstance(target, str) or not target.strip():
        return None
    target = target.strip()
    for index, concept in enumerate(data.get("concepts") or []):
        if isinstance(concept, dict) and concept.get("id") == target:
            return str(index)

    parsed = _split_target_ref(target)
    if parsed:
        term, context = parsed
        for index, concept in enumerate(data.get("concepts") or []):
            if not isinstance(concept, dict):
                continue
            if concept.get("term", "").strip().casefold() == term.strip().casefold():
                if context and context.casefold() != CONTEXT_SHARED.casefold():
                    if concept.get("context", "").strip().casefold() == context.casefold():
                        return str(index)
                elif concept.get("context", "").strip().casefold() == CONTEXT_SHARED.casefold():
                    return str(index)
    return None


def validate(data: Any, schema_path: Path | None, run_cue: bool, require_cue: bool) -> Report:
    report = Report()
    if not run_cue:
        report.skip("CUE_SKIPPED", "CUE validation was not run")
    if not isinstance(data, dict):
        report.error("INVALID_ROOT", "vocabulary root must be a mapping")
        return report

    version = data.get("version")
    if not isinstance(version, int) or isinstance(version, bool):
        report.error("INVALID_TYPE", "'version' must be an integer")
    elif version < 1:
        report.error("INVALID_VERSION", "'version' must be >= 1")

    concepts = data.get("concepts")
    if not isinstance(concepts, list):
        report.error("INVALID_TYPE", "'concepts' must be a list")
        concepts = []

    contexts = _context_set(data, report)

    seen_ids: dict[str, int] = {}
    seen_terms: dict[tuple[str, str], int] = {}
    seen_aliases: dict[tuple[str, str], int] = {}
    resolved: dict[int, str] = {}

    for index, concept in enumerate(concepts):
        if not isinstance(concept, dict):
            report.error("INVALID_CONCEPT", f"concepts[{index}] must be a mapping")
            continue

        values: dict[str, str | None] = {}
        for field in REQUIRED_FIELDS:
            values[field] = _check_string_field(report, concept, index, field)

        concept_id = values.get("id")
        if concept_id and not ID_RE.match(concept_id):
            report.error("INVALID_ID", f"concept {concept_id!r} must use dot-separated lowercase identifiers", id=concept_id, index=str(index))
        if concept_id:
            if concept_id in seen_ids:
                report.error("DUPLICATE_ID", f"concept ID {concept_id!r} is duplicated", id=concept_id, first_index=str(seen_ids[concept_id]), index=str(index))
            else:
                seen_ids[concept_id] = index
            resolved[index] = concept_id

        term = values.get("term")
        context = values.get("context")
        if term and context:
            key = (term.strip().casefold(), context.strip())
            if key in seen_terms:
                report.error("DUPLICATE_TERM_CONTEXT", f"term {term!r} is duplicated in context {context!r}", term=term, context=context, first_index=str(seen_terms[key]), index=str(index))
            else:
                seen_terms[key] = index

        status = values.get("status")
        if status is not None and status not in STATUSES:
            report.error("INVALID_STATUS", f"status {status!r} must be one of {sorted(STATUSES)}", status=status, index=str(index))

        if context is not None and context.strip() not in contexts:
            report.error("UNKNOWN_CONTEXT", f"unknown context {context!r}; use a declared context or 'Cross-context'", context=context, index=str(index))

        aliases = _as_string_list(report, concept, index, "aliases")
        seen_alias_here: set[str] = set()
        for alias in aliases:
            key = (alias.casefold(), context or "")
            if key in seen_alias_here:
                report.error("DUPLICATE_ALIAS", f"alias {alias!r} is duplicated in concept {concept_id or index!r}", alias=alias, index=str(index))
            seen_alias_here.add(key)
            if term and alias.casefold() == term.casefold():
                report.warn("REDUNDANT_ALIAS", f"alias {alias!r} duplicates the preferred term", alias=alias, index=str(index))
            akey = (alias.casefold(), context or "")
            if akey in seen_aliases:
                report.warn("DUPLICATE_ALIAS_OTHER", f"alias {alias!r} is also used in another entry", alias=alias, first_index=str(seen_aliases[akey]), index=str(index))
            else:
                seen_aliases[akey] = index

        related = _as_string_list(report, concept, index, "related")
        for target in related:
            if _resolve_target(data, target, contexts) is None:
                report.error("UNRESOLVED_RELATED", f"related target {target!r} does not resolve to a concept", target=target, index=str(index))

        deprecated_by = _optional_string(concept, "deprecated_by")
        if status == "deprecated":
            if not deprecated_by:
                report.error("DEPRECATED_WITHOUT_REPLACEMENT", f"deprecated concept {concept_id or index!r} must declare 'deprecated_by'", index=str(index))
            elif _resolve_target(data, deprecated_by, contexts) is None:
                report.error("UNRESOLVED_DEPRECATED_BY", f"deprecated_by {deprecated_by!r} does not resolve to a concept", target=deprecated_by, index=str(index))
        elif deprecated_by:
            report.warn("DEPRECATION_ON_ACTIVE_ENTRY", f"concept {concept_id or index!r} declares 'deprecated_by' but is not deprecated", index=str(index))

        if status == "approved":
            if not _optional_string(concept, "approved_by"):
                report.error("APPROVAL_REQUIRED", f"approved concept {concept_id or index!r} must declare 'approved_by'", index=str(index))
            if not _optional_string(concept, "provenance"):
                report.error("PROVENANCE_REQUIRED", f"approved concept {concept_id or index!r} must declare 'provenance'", index=str(index))
            approved_at = concept.get("approved_at")
            if approved_at is None or (isinstance(approved_at, str) and not approved_at.strip()):
                report.error("APPROVAL_REQUIRED", f"approved concept {concept_id or index!r} must declare 'approved_at'", index=str(index))
        if status == "provisional" and _optional_string(concept, "approved_by"):
            report.warn("PROVISIONAL_APPROVED", f"provisional concept {concept_id or index!r} declares an approver; consider status 'approved' with full provenance", index=str(index))

        if concept.get("ambiguous") is True:
            if not _optional_string(concept, "ambiguous_note"):
                report.error("AMBIGUOUS_NOTE_REQUIRED", f"ambiguous concept {concept_id or index!r} must declare why it is ambiguous", index=str(index))
        elif concept.get("ambiguous") not in (None, False):
            report.error("INVALID_TYPE", f"'ambiguous' must be a boolean for concept {concept_id or index!r}", index=str(index))

        if "context_map" in concept:
            mapping = concept.get("context_map")
            if not isinstance(mapping, list):
                report.error("INVALID_TYPE", f"'context_map' must be a list for concept {concept_id or index!r}", index=str(index))
            else:
                for item_index, item in enumerate(mapping):
                    if not isinstance(item, dict) or not all(_is_non_empty_string(item.get(k)) for k in ("term", "context", "note")):
                        report.error("INVALID_MAPPING", f"context_map[{item_index}] must contain non-empty 'term', 'context', and 'note'", index=str(index), item=str(item_index))
                    elif item.get("context") not in contexts:
                        report.error("UNKNOWN_CONTEXT", f"context_map[{item_index}] references unknown context {item.get('context')!r}", context=item.get("context"), index=str(index))
                    else:
                        matched = any(
                            isinstance(candidate, dict)
                            and (_optional_string(candidate, "term") or "").strip().casefold() == str(item.get("term", "")).strip().casefold()
                            and (_optional_string(candidate, "context") or "").casefold()
                            == item["context"].strip().casefold()
                            for candidate in concepts
                        )
                        if not matched:
                            report.error("UNRESOLVED_MAPPING", f"context_map[{item_index}] term {item.get('term')!r} not found in context {item.get('context')!r}", index=str(index), item=str(item_index))

        if values.get("definition") and PLACEHOLDER_RE.search(values["definition"]):
            report.error("PLACEHOLDER", f"definition for {concept_id or index!r} contains an unresolved placeholder", index=str(index))


    by_term: dict[str, list[int]] = {}
    for index, concept in enumerate(concepts):
        if isinstance(concept, dict) and _optional_string(concept, "term"):
            by_term.setdefault(concept["term"].strip().casefold(), []).append(index)
    for _term, indexes in by_term.items():
        if len(indexes) < 2:
            continue
        contexts_here = {(_optional_string(concepts[i], "context") or "").strip() for i in indexes if isinstance(concepts[i], dict)}
        definitions = {(_optional_string(concepts[i], "definition") or "").strip() for i in indexes if isinstance(concepts[i], dict)}
        if len(contexts_here) > 1 and len(definitions) > 1:
            report.warn("CROSS_CONTEXT_DIFFERENCE", "term used across contexts with different definitions; confirm the difference is intentional", term=_term, indexes=", ".join(str(i) for i in indexes))

    if run_cue:
        report = _run_cue(report, data, schema_path, require_cue)
    return report


def _run_cue(report: Report, data: dict, schema_path: Path | None, require_cue: bool) -> Report:
    cue = shutil.which("cue")
    if cue is None:
        message = "cue executable not found"
        if require_cue:
            report.error("CUE_UNAVAILABLE", message)
        else:
            report.skip("CUE_SKIPPED", message)
        return report
    if schema_path is None:
        message = "no CUE schema path provided"
        if require_cue:
            report.error("CUE_SCHEMA_MISSING", message)
        else:
            report.skip("CUE_SKIPPED", message)
        return report
    if not schema_path.is_file():
        message = f"CUE schema not found: {schema_path}"
        if require_cue:
            report.error("CUE_SCHEMA_MISSING", message)
        else:
            report.skip("CUE_SKIPPED", message)
        return report

    import tempfile

    with tempfile.TemporaryDirectory(prefix="vocab-cue-") as tmp:
        tmp_path = Path(tmp)
        data_path = tmp_path / "vocabulary.json"
        data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        schema_arg = schema_path.resolve()
        data_arg = data_path.resolve()
        result = subprocess.run([cue, "vet", "--", str(schema_arg), str(data_arg)], text=True, capture_output=True)
        if result.returncode != 0:
            for line in (result.stderr or result.stdout).splitlines():
                if line.strip():
                    report.error("CUE_VIOLATION", line.strip(), source="cue")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a canonical project vocabulary.")
    parser.add_argument("vocabulary", type=Path)
    parser.add_argument("--schema", type=Path, default=None, help="CUE schema path")
    parser.add_argument("--json", type=Path, default=None, help="write a machine-readable report")
    parser.add_argument("--require-cue", action="store_true", help="treat missing CUE/schema as an error")
    parser.add_argument("--no-cue", action="store_true", help="skip CUE even if available")
    parser.add_argument("--strict", action="store_true", help="warnings also fail the run")
    args = parser.parse_args()

    try:
        output = project_path(args.json) if args.json else None
        schema = None
        if args.schema is not None:
            bundled = Path(__file__).resolve().parents[1] / "schemas" / "vocabulary.cue"
            schema = bundled if args.schema.resolve() == bundled else project_path(args.schema)
            if schema.suffix != ".cue":
                raise ValueError("expected a CUE schema")
        data = yaml.safe_load(read_yaml(args.vocabulary))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"ERROR: cannot read vocabulary: {exc}", file=sys.stderr)
        return 2

    report = validate(data, schema, run_cue=not args.no_cue, require_cue=args.require_cue)
    if args.strict:
        report.errors.extend(report.warnings)

    status = "PASS" if report.ok else "FAIL"
    if report.skipped and not report.errors:
        status = "DEGRADED"
    if args.require_cue and any(s["code"] == "CUE_SKIPPED" for s in report.skipped):
        status = "FAIL"
        report.error("CUE_REQUIRED", "CUE is required but did not execute")

    summary = {
        "tool": TOOL,
        "version": VERSION,
        "status": status,
        "errors": len(report.errors),
        "warnings": len(report.warnings),
        "skipped": len(report.skipped),
        "concepts": len(data.get("concepts") or []) if isinstance(data, dict) else 0,
        "errors_detail": report.errors,
        "warnings_detail": report.warnings,
        "skipped_detail": report.skipped,
    }

    for item in report.errors:
        print(f"ERROR [{item['code']}] {item['message']}", file=sys.stderr)
    for item in report.warnings:
        print(f"WARN  [{item['code']}] {item['message']}", file=sys.stderr)
    for item in report.skipped:
        print(f"SKIP  [{item['code']}] {item['message']}", file=sys.stderr)
    print(f"{TOOL} {VERSION}: {status} ({summary['concepts']} concept(s), {summary['errors']} error(s), {summary['warnings']} warning(s), {summary['skipped']} skipped)")

    if output is not None:
        output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if status == "FAIL":
        return 1
    if status == "DEGRADED":
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())