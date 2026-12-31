import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = SKILL_ROOT / "assets" / "pr-body-template.md"
FENCE_RE = re.compile(r"```pr-risk-json\n(.*?)\n```", re.S)
CHECKLIST_RE = re.compile(r"## Acceptance criteria\n\n.*?(?=\n## Machine-readable manifest)", re.S)
HEADER_RE = re.compile(r"^\*\*Status:\*\*.*$", re.M)
STATUSES = {"pending", "passed", "failed", "blocked", "manual"}
AC_ID_RE = re.compile(r"^AC-\d{2}$")
REDACTIONS = [
    (re.compile(r"(?i)(authorization\s*:\s*)\S+"), r"\1<redacted>"),
    (re.compile(r"(?i)\b(token|password|secret|api_key)(\s*[:=]\s*)\S+"), r"\1\2<redacted>"),
]


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def extract_manifest(body):
    matches = FENCE_RE.findall(body)
    if len(matches) != 1:
        raise ValueError("expected exactly one pr-risk-json fenced block")
    return json.loads(matches[0])


def render_manifest(manifest):
    return "```pr-risk-json\n" + json.dumps(manifest, indent=2, sort_keys=True) + "\n```"


def build_checklist(criteria):
    lines = []
    for item in criteria:
        checked = item.get("status") in {"passed", "manual"}
        mark = "[x]" if checked else "[ ]"
        evidence = item.get("evidence") or "pending"
        lines.append(f"- {mark} **{item['id']}** — {item['statement']} — _{evidence}_")
    return "\n".join(lines)


def replace_checklist(body, checklist):
    replacement = f"## Acceptance criteria\n\n{checklist}\n"
    updated, count = CHECKLIST_RE.subn(replacement, body, count=1)
    if count != 1:
        raise ValueError("acceptance criteria section not found")
    return updated


def replace_manifest_block(body, manifest):
    updated, count = FENCE_RE.subn(lambda match: render_manifest(manifest), body, count=1)
    if count != 1:
        raise ValueError("pr-risk-json block not found")
    return updated


def replace_header(body, manifest):
    risk = manifest["risk"]
    pr = manifest["pr"]
    ready = all(
        item.get("status") in {"passed", "manual"}
        for item in manifest["acceptance_criteria"]
        if item.get("required")
    )
    status = "Ready for review" if ready else "Draft"
    head = (pr.get("head_sha") or "unknown")[:7]
    line = f"**Status:** {status} · **Risk:** {risk['verdict'].upper()} · **Head:** `{head}` · **Generated:** {manifest['generated_at']}"
    updated, count = HEADER_RE.subn(line, body, count=1)
    if count != 1:
        raise ValueError("status header not found")
    return updated


def reading(value, kind):
    if value < 25:
        level = "low"
    elif value < 50:
        level = "moderate"
    elif value < 75:
        level = "elevated"
    else:
        level = "high"
    if kind == "damage":
        return f"{level} potential impact"
    return f"{level} failure likelihood"


def build_architecture(risk, manifest):
    change = manifest["change"]
    lines = [
        f"- Files changed: {change.get('files_changed')} (+{change.get('additions')} / -{change.get('deletions')}).",
        f"- Diagram: {change.get('diagram_type')} — {(risk.get('diagram') or {}).get('title', 'Change flow')}.",
    ]
    factors = risk.get("factors") or []
    if factors:
        lines.append("- Key factors:")
        for factor in factors[:5]:
            lines.append(f"  - {factor['id']}: {factor.get('evidence', '')} (impact {factor.get('impact')}).")
    else:
        lines.append("- No factors were declared; review the diff manually.")
    lines.append("- See the PR Artifact for the risk gauges and the architectural diagram.")
    return "\n".join(lines)


def build_review(risk, criteria):
    lines = []
    unknown = [factor for factor in risk.get("factors") or [] if "unknown" in factor.get("evidence", "")]
    if unknown:
        lines.append("- Unknowns: " + "; ".join(factor.get("evidence", "") for factor in unknown))
    open_items = [item for item in criteria if item.get("status") in {"pending", "failed", "blocked"}]
    if open_items:
        lines.append("- Open acceptance criteria: " + ", ".join(item["id"] for item in open_items) + ".")
    else:
        lines.append("- All acceptance criteria are satisfied or explicitly waived.")
    lines.append("- Review the diff and the PR Artifact before merging.")
    return "\n".join(lines)


def build_rollout(risk):
    requirements = risk.get("verdict", {}).get("requirements") or []
    lines = []
    if requirements:
        lines.append("- Required before merge: " + "; ".join(requirements) + ".")
    lines.append("- Define a rollback path and observability signals before merge.")
    lines.append("- Use a canary or staging check when the risk model requires it.")
    return "\n".join(lines)


def manifest_from_risk(risk, criteria, now, artifact_path):
    pr = risk.get("pr") or {}
    change = risk.get("change") or {}
    freshness = risk.get("freshness") or {"status": "fresh", "head_sha": pr.get("head_sha")}
    return {
        "schema_version": "pr-body/1",
        "generated_at": now,
        "generator": "pr_body.py/1",
        "pr": pr,
        "risk": {
            "model_version": risk.get("model_version"),
            "failure_chance": risk["metrics"]["failure_chance"]["value"],
            "potential_damage": risk["metrics"]["potential_damage"]["value"],
            "overall_risk_index": risk["metrics"]["overall_risk_index"]["value"],
            "verdict": risk["verdict"]["level"],
            "required_approvals": risk["verdict"]["required_approvals"],
            "requirements": risk["verdict"].get("requirements", []),
            "freshness": freshness,
        },
        "change": {
            "diagram_type": change.get("diagram_type") or (risk.get("diagram") or {}).get("type"),
            "summary": change.get("summary") or "",
            "files_changed": change.get("files_changed"),
            "additions": change.get("additions"),
            "deletions": change.get("deletions"),
        },
        "acceptance_criteria": criteria,
        "update": {
            "command": f"python3 scripts/rebuild_pr_report.py --pr {pr.get('number')} --body pr-body.md --artifact {artifact_path}",
            "stale": False,
        },
    }


def normalize_criteria(data):
    if isinstance(data, dict):
        items = data.get("criteria")
    else:
        items = data
    if not isinstance(items, list):
        raise ValueError("criteria must be a list or an object with a criteria list")
    seen = set()
    normalized = []
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError("each criterion must be an object")
        criterion_id = raw.get("id")
        statement = raw.get("statement")
        if not isinstance(criterion_id, str) or not AC_ID_RE.match(criterion_id):
            raise ValueError(f"invalid criterion id: {criterion_id!r}")
        if criterion_id in seen:
            raise ValueError(f"duplicate criterion id: {criterion_id}")
        if not isinstance(statement, str) or not statement.strip() or "\n" in statement:
            raise ValueError(f"invalid statement for {criterion_id}")
        verification = raw.get("verification") or {}
        if not isinstance(verification, dict) or not verification.get("type"):
            raise ValueError(f"criterion {criterion_id} needs a verification type")
        seen.add(criterion_id)
        normalized.append({
            "id": criterion_id,
            "statement": statement,
            "required": bool(raw.get("required", True)),
            "status": raw.get("status") or "pending",
            "verification": verification,
            "evidence": raw.get("evidence"),
            "verified_at": raw.get("verified_at"),
            "commit": raw.get("commit"),
        })
    normalized.sort(key=lambda item: item["id"])
    return normalized


def render_body(template, manifest, criteria, risk):
    risk_manifest = manifest["risk"]
    change = manifest["change"]
    pr = manifest["pr"]
    values = {
        "TITLE": pr.get("title") or "Pull request",
        "STATUS": "Ready for review" if all(
            item.get("status") in {"passed", "manual"}
            for item in manifest["acceptance_criteria"]
            if item.get("required")
        ) else "Draft",
        "VERDICT_LABEL": risk_manifest["verdict"].upper(),
        "HEAD_SHA_SHORT": (pr.get("head_sha") or "unknown")[:7],
        "GENERATED_AT": manifest["generated_at"],
        "SUMMARY": f"This PR changes {change.get('files_changed')} files (+{change.get('additions')} / -{change.get('deletions')}). It is scored {risk_manifest['verdict']} with failure chance {risk_manifest['failure_chance']}%, potential damage {risk_manifest['potential_damage']} points, and an overall risk index of {risk_manifest['overall_risk_index']}%.",
        "FAILURE_CHANCE": str(risk_manifest["failure_chance"]),
        "FAILURE_READING": reading(risk_manifest["failure_chance"], "failure"),
        "POTENTIAL_DAMAGE": str(risk_manifest["potential_damage"]),
        "DAMAGE_READING": reading(risk_manifest["potential_damage"], "damage"),
        "OVERALL_RISK_INDEX": str(risk_manifest["overall_risk_index"]),
        "OVERALL_READING": reading(risk_manifest["overall_risk_index"], "failure"),
        "REQUIRED_APPROVALS": str(risk_manifest["required_approvals"]),
        "FRESHNESS_STATUS": str(risk_manifest["freshness"].get("status", "unknown")).upper(),
        "FRESHNESS_SHA": (risk_manifest["freshness"].get("head_sha") or "unknown")[:7],
        "ARCHITECTURE": build_architecture(risk, manifest),
        "AC_CHECKLIST": build_checklist(criteria),
        "MANIFEST_JSON": json.dumps(manifest, indent=2),
        "REVIEW_NOTES": build_review(risk, criteria),
        "ROLLOUT": build_rollout(risk),
        "UPDATE_COMMAND": manifest["update"]["command"],
    }
    output = template
    for key, value in values.items():
        output = output.replace("{{" + key + "}}", str(value))
    leftover = sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}", output)))
    if leftover:
        raise ValueError("unreplaced template tokens: " + ", ".join(leftover))
    return output


def redact(text):
    for pattern, replacement in REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


def summarize(output):
    redacted = redact(output or "")
    digest = hashlib.sha256((output or "").encode("utf-8")).hexdigest()[:16]
    return redacted[:500] + f" [sha256:{digest}]"


def run_verification(item, workdir, timeout=300):
    verification = item.get("verification") or {}
    kind = verification.get("type")
    if kind == "command":
        try:
            result = subprocess.run(verification.get("command", ""), shell=True, cwd=str(workdir),
                                    capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "blocked", "timed out", None
        output = (result.stdout or "") + (result.stderr or "")
        if result.returncode == 0:
            return "passed", summarize(output), result.returncode
        return "failed", summarize(output), result.returncode
    if kind == "file_exists":
        path = verification.get("path") or verification.get("command")
        exists = bool(path) and (Path(workdir) / path).exists()
        return ("passed" if exists else "failed"), ("found " + path if exists else "missing " + str(path)), 0 if exists else 1
    if kind == "git_contains":
        needle = verification.get("needle") or verification.get("command")
        result = subprocess.run(["git", "grep", "-q", "--", needle or ""], cwd=str(workdir),
                                capture_output=True, text=True)
        return ("passed" if result.returncode == 0 else "failed"), "git grep matched" if result.returncode == 0 else "git grep did not match", result.returncode
    if kind == "manual":
        return None, "manual evidence required", None
    raise ValueError(f"unsupported verification type: {kind!r}")


def apply_sets(manifest, sets, evidence, actor, allow_content_change, allow_stale_evidence, commit):
    criteria = manifest["acceptance_criteria"]
    by_id = {item["id"]: item for item in criteria}
    target = None
    for raw_set in sets or []:
        if "=" not in raw_set:
            raise ValueError(f"invalid --set (expected ID.field=value): {raw_set}")
        key, value = raw_set.split("=", 1)
        if "." not in key:
            raise ValueError(f"invalid --set (expected ID.field=value): {raw_set}")
        criterion_id, field = key.split(".", 1)
        if criterion_id not in by_id:
            raise ValueError(f"unknown criterion: {criterion_id}")
        item = by_id[criterion_id]
        if field in {"id", "statement", "required"} and not allow_content_change:
            raise ValueError(f"content field {field} requires --allow-content-change")
        if field not in {"status", "evidence", "verified_at", "commit"} and field not in {"id", "statement", "required"}:
            raise ValueError(f"unknown criterion field: {field}")
        value = raw_set.split("=", 1)[1]
        if field == "status":
            if value not in STATUSES:
                raise ValueError(f"invalid status: {value}")
            item["status"] = value
        elif field == "evidence":
            item["evidence"] = value
        elif field == "verified_at":
            item["verified_at"] = value
        elif field == "commit":
            item["commit"] = value
        elif field == "required":
            item["required"] = value.lower() in {"true", "1", "yes"}
        elif field == "statement":
            item["statement"] = value
        elif field == "id":
            raise ValueError("criterion IDs are immutable")
        target = criterion_id
    if target and evidence is not None:
        prefix = f"{actor}: " if actor else ""
        by_id[target]["evidence"] = prefix + evidence
    for item in criteria:
        if item.get("status") in {"passed", "manual"}:
            if not item.get("evidence") and not allow_stale_evidence:
                raise ValueError(f"{item['id']} is {item['status']} without evidence")
            if not item.get("verified_at"):
                item["verified_at"] = now_utc()
            if not item.get("commit"):
                item["commit"] = commit or (manifest.get("pr") or {}).get("head_sha")
            if commit and item.get("commit") != commit and not allow_stale_evidence:
                raise ValueError(f"{item['id']} commit does not match --commit without --allow-stale-evidence")
    return manifest


def consistency_problems(body, manifest):
    problems = []
    expected_checklist = build_checklist(manifest["acceptance_criteria"])
    match = re.search(r"## Acceptance criteria\n\n(.*?)(?=\n## Machine-readable manifest)", body, re.S)
    if not match:
        problems.append("acceptance criteria section not found")
    elif match.group(1).strip() != expected_checklist:
        problems.append("checklist does not match the manifest")
    if FENCE_RE.findall(body).__len__() != 1:
        problems.append("expected exactly one pr-risk-json block")
    else:
        try:
            embedded = json.loads(FENCE_RE.search(body).group(1))
        except json.JSONDecodeError:
            problems.append("manifest is not valid JSON")
        else:
            if embedded != manifest:
                problems.append("embedded manifest does not match the parsed manifest")
    if len(body) > 60000:
        problems.append("body exceeds 60000 characters")
    return problems


def required_open(manifest):
    return [
        item for item in manifest["acceptance_criteria"]
        if item.get("required") and item.get("status") not in {"passed", "manual"}
    ]


def write_body(path, body):
    if len(body) > 60000:
        raise ValueError("body exceeds 60000 characters")
    Path(path).write_text(body, encoding="utf-8")


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def build_create(args):
    risk = load_json(args.risk)
    criteria = normalize_criteria(load_json(args.criteria))
    now = args.now or now_utc()
    manifest = manifest_from_risk(risk, criteria, now, args.artifact)
    template = Path(args.template).read_text(encoding="utf-8") if args.template else DEFAULT_TEMPLATE.read_text(encoding="utf-8")
    body = render_body(template, manifest, criteria, risk)
    if args.dry_run:
        print(body)
        return 0
    write_body(args.out, body)
    print(f"wrote {args.out}")
    return None


def build_read(args):
    body = Path(args.body).read_text(encoding="utf-8")
    manifest = extract_manifest(body)
    if args.format == "json":
        print(json.dumps(manifest, indent=2))
        return 0
    print(f"PR #{manifest['pr'].get('number')}: {manifest['pr'].get('title')}")
    print(f"Risk: {manifest['risk']['verdict']} ({manifest['risk']['overall_risk_index']}%)")
    for item in manifest["acceptance_criteria"]:
        print(f"{item['id']} [{item['status']}] {'required' if item.get('required') else 'optional'}: {item['statement']}")
    return None


def update_manifest(args, manifest):
    if args.repair:
        return manifest
    if args.set or args.evidence is not None or args.run_checks:
        if args.run_checks:
            body = Path(args.body).read_text(encoding="utf-8")
            workdir = Path(args.workdir)
            for item in manifest["acceptance_criteria"]:
                status, evidence, _ = run_verification(item, workdir)
                if status:
                    item["status"] = status
                    item["evidence"] = evidence
                    item["verified_at"] = args.now or now_utc()
                    item["commit"] = (manifest.get("pr") or {}).get("head_sha")
        if args.set or args.evidence is not None:
            manifest = apply_sets(
                manifest,
                args.set,
                args.evidence,
                args.actor,
                args.allow_content_change,
                args.allow_stale_evidence,
                (manifest.get("pr") or {}).get("head_sha"),
            )
    return manifest


def build_update(args):
    body = Path(args.body).read_text(encoding="utf-8")
    manifest = extract_manifest(body)
    manifest = update_manifest(args, manifest)
    updated = replace_header(body, manifest)
    updated = replace_checklist(updated, build_checklist(manifest["acceptance_criteria"]))
    updated = replace_manifest_block(updated, manifest)
    problems = consistency_problems(updated, manifest)
    if problems:
        print("errors: " + "; ".join(problems), file=sys.stderr)
        return 1
    if args.dry_run:
        print(updated)
        return 0
    write_body(args.out or args.body, updated)
    print(f"wrote {args.out or args.body}")
    return 0


def normalize_body(body, manifest):
    updated = replace_header(body, manifest)
    updated = replace_checklist(updated, build_checklist(manifest["acceptance_criteria"]))
    updated = replace_manifest_block(updated, manifest)
    return updated


def build_test(args):
    body = Path(args.body).read_text(encoding="utf-8")
    manifest = extract_manifest(body)
    if args.run_checks:
        workdir = Path(args.workdir)
        for item in manifest["acceptance_criteria"]:
            status, evidence, _ = run_verification(item, workdir)
            if status:
                item["status"] = status
                item["evidence"] = evidence
                item["verified_at"] = args.now or now_utc()
                item["commit"] = (manifest.get("pr") or {}).get("head_sha")
        manifest["acceptance_criteria"].sort(key=lambda item: item["id"])
        updated = normalize_body(body, manifest)
        problems = consistency_problems(updated, manifest)
        if problems:
            print("errors: " + "; ".join(problems), file=sys.stderr)
            return 1
        open_items = required_open(manifest)
        if open_items:
            print("open required criteria: " + ", ".join(item["id"] for item in open_items), file=sys.stderr)
            return 1
        write_body(args.out or args.body, updated)
        print("all required criteria satisfied")
        return 0
    if args.repair:
        manifest["acceptance_criteria"].sort(key=lambda item: item["id"])
        updated = normalize_body(body, manifest)
        problems = consistency_problems(updated, manifest)
        if problems:
            print("errors: " + "; ".join(problems), file=sys.stderr)
            return 1
        write_body(args.out or args.body, updated)
        print("repaired body")
        return 0
    problems = consistency_problems(body, manifest)
    if problems:
        print("errors: " + "; ".join(problems), file=sys.stderr)
        return 1
    open_items = required_open(manifest)
    print(f"required open: {len(open_items)}")
    if args.strict and open_items:
        print("strict: open required criteria: " + ", ".join(item["id"] for item in open_items), file=sys.stderr)
        return 1
    if args.dry_run:
        print(json.dumps(manifest, indent=2))
    if args.out:
        write_body(args.out, body)
    return 0


def build_delete(args):
    path = Path(args.body)
    if not path.exists():
        print(f"error: not found: {path}", file=sys.stderr)
        return 2
    body = path.read_text(encoding="utf-8")
    if "pr-risk-json" not in body and not args.force:
        print("error: file does not look like a generated PR body; use --force", file=sys.stderr)
        return 2
    if not args.yes:
        print("error: delete requires --yes", file=sys.stderr)
        return 2
    path.unlink()
    print(f"deleted {path}")
    return 0


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create")
    create.add_argument("--risk", required=True)
    create.add_argument("--criteria", required=True)
    create.add_argument("--out", required=True)
    create.add_argument("--template", default=None)
    create.add_argument("--now")
    create.add_argument("--artifact", default="pr-artifact.html")
    create.add_argument("--dry-run", action="store_true")
    create.set_defaults(func=build_create)

    read = sub.add_parser("read")
    read.add_argument("body")
    read.add_argument("--format", choices=["json", "table"], default="table")
    read.set_defaults(func=build_read)

    update = sub.add_parser("update")
    update.add_argument("body")
    update.add_argument("--set", action="append", default=[])
    update.add_argument("--evidence")
    update.add_argument("--actor", default="agent")
    update.add_argument("--now")
    update.add_argument("--out")
    update.add_argument("--workdir", default=".")
    update.add_argument("--run-checks", action="store_true")
    update.add_argument("--allow-content-change", action="store_true")
    update.add_argument("--allow-stale-evidence", action="store_true")
    update.add_argument("--repair", action="store_true")
    update.add_argument("--dry-run", action="store_true")
    update.set_defaults(func=build_update)

    test = sub.add_parser("test")
    test.add_argument("body")
    test.add_argument("--run-checks", action="store_true")
    test.add_argument("--repair", action="store_true")
    test.add_argument("--out")
    test.add_argument("--workdir", default=".")
    test.add_argument("--now")
    test.add_argument("--strict", action="store_true")
    test.add_argument("--dry-run", action="store_true")
    test.set_defaults(func=build_test)

    delete = sub.add_parser("delete")
    delete.add_argument("body")
    delete.add_argument("--yes", action="store_true")
    delete.add_argument("--force", action="store_true")
    delete.set_defaults(func=build_delete)

    args = parser.parse_args()
    try:
        result = args.func(args)
        return 0 if result is None else result
    except (ValueError, OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
