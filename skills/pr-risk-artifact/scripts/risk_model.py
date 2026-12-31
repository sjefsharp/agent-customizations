import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import cli_safety

DOMAIN_WEIGHTS = {
    "payments": 25,
    "auth": 25,
    "data_model": 20,
    "public_api": 20,
    "infra": 15,
    "dependencies": 10,
    "ui": 5,
    "config": 5,
    "docs": 0,
    "tests": 0,
}


def clamp(value):
    return max(0, min(100, value))


def input_fingerprint(context):
    payload = json.dumps(context, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def derive_factors(signals, domains, unknown):
    factors = []
    conclusion = signals.get("ci_conclusion")
    if conclusion == "failure":
        factors.append({"id": "F1", "metric": "failure_chance", "impact": 15, "evidence": "CI conclusion is failure."})
    if signals.get("data_migration"):
        factors.append({"id": "F2", "metric": "potential_damage", "impact": 15, "evidence": "The change includes a data migration."})
    if signals.get("public_api_change"):
        factors.append({"id": "F3", "metric": "potential_damage", "impact": 10, "evidence": "The change alters a public API."})
    if signals.get("security_sensitive"):
        factors.append({"id": "F4", "metric": "potential_damage", "impact": 5, "evidence": "The change touches security-sensitive code."})
    if signals.get("reversibility") == "low":
        factors.append({"id": "F5", "metric": "failure_chance", "impact": 5, "evidence": "The change is difficult to reverse."})
    if domains:
        factors.append({"id": "F6", "metric": "potential_damage", "impact": min(35, sum(DOMAIN_WEIGHTS.get(domain, 0) for domain in domains)), "evidence": "Affected domains: " + ", ".join(domains) + "."})
    if unknown:
        factors.append({"id": "F7", "metric": "overall_risk_index", "impact": min(50, unknown * 10), "evidence": f"{unknown} required signal(s) are unknown."})
    factors.sort(key=lambda item: (-item["impact"], item["id"]))
    return factors[:7]


def verdict_for(overall):
    if overall < 25:
        return "low"
    if overall < 50:
        return "medium"
    if overall < 75:
        return "high"
    return "critical"


def compute(context, now):
    diff = context["diff"]
    signals = context["signals"]
    domains = signals.get("affected_domains") or []
    coverage = signals.get("test_coverage_delta")
    unknown = sum(1 for value in (coverage, signals.get("ci_conclusion"), signals.get("reversibility")) if value is None)

    failure = 5
    failure += min(20, int(diff.get("files_changed", 0)))
    if coverage is None:
        failure += 10
    else:
        failure += min(15, max(0.0, -float(coverage)) * 2)
    conclusion = signals.get("ci_conclusion")
    failure += {"failure": 15, "pending": 5}.get(conclusion, 0)
    if signals.get("security_sensitive"):
        failure += 8
    if signals.get("data_migration"):
        failure += 8
    if signals.get("public_api_change"):
        failure += 8
    failure += min(10, len(domains) * 3)
    if signals.get("reversibility") == "low":
        failure += 5
    failure = clamp(failure + min(20, unknown * 2))

    damage = 5
    damage += min(35, sum(DOMAIN_WEIGHTS.get(domain, 0) for domain in domains))
    damage += min(15, len(domains) * 5)
    damage += min(15, (int(diff.get("additions", 0)) + int(diff.get("deletions", 0))) // 50)
    if signals.get("data_migration"):
        damage += 15
    if signals.get("public_api_change"):
        damage += 10
    if signals.get("security_sensitive"):
        damage += 5
    if signals.get("infrastructure_change"):
        damage += 5
    if signals.get("reversibility") == "low":
        damage += 5
    damage = clamp(damage + min(20, unknown * 2))

    uncertainty = min(50, unknown * 10)
    overall = int(round(0.50 * failure + 0.35 * damage + 0.15 * uncertainty))

    level = verdict_for(overall)

    requirements = []
    if level in {"high", "critical"}:
        requirements.extend(["senior review", "staging canary deploy"])
    if level == "critical":
        requirements.append("incident review")

    diagram = context.get("diagram")
    if not isinstance(diagram, dict) or not diagram.get("nodes"):
        diagram = {"type": "flow", "title": "Change flow", "nodes": [], "edges": []}

    return {
        "schema_version": "risk/1",
        "model_version": "1.0.0",
        "computed_at": now,
        "input_fingerprint": input_fingerprint(context),
        "metrics": {
            "failure_chance": {"value": int(failure), "unit": "percent"},
            "potential_damage": {"value": int(damage), "unit": "points"},
            "overall_risk_index": {"value": overall, "unit": "percent"},
        },
        "verdict": {
            "level": level,
            "label": level.upper(),
            "required_approvals": {"low": 1, "medium": 2, "high": 2, "critical": 2}[level],
            "requirements": requirements,
        },
        "pr": context.get("pull_request"),
        "change": {
            "diagram_type": diagram.get("type"),
            "summary": (context.get("pull_request") or {}).get("title") or "",
            "files_changed": diff.get("files_changed"),
            "additions": diff.get("additions"),
            "deletions": diff.get("deletions"),
        },
        "freshness": {"status": "fresh", "head_sha": (context.get("pull_request") or {}).get("head_sha")},
        "factors": derive_factors(signals, domains, unknown),
        "diagram": diagram,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--now")
    args = parser.parse_args()
    allowed = cli_safety.allowed_roots(Path(__file__).resolve().parents[1])
    context = cli_safety.safe_path(args.context, allowed, "context", must_exist=True, want_file=True)
    output = cli_safety.safe_path(args.out, allowed, "output", must_exist=False)
    now = args.now or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if args.now:
        now = cli_safety.safe_now(args.now, "timestamp")
    with open(context, encoding="utf-8") as handle:
        data = json.load(handle)
    result = compute(data, now)
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except cli_safety.CliError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)
