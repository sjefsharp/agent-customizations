import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import quote

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = SKILL_ROOT / "assets" / "pr-artifact-template.html"
MANIFEST_RE = re.compile(r'<script type="application/json" id="pr-risk-manifest">(.*?)</script>', re.S)
GAUGE_SLOTS = {
    "failure_chance": "pr-risk-gauge-failure_chance",
    "potential_damage": "pr-risk-gauge-potential_damage",
    "overall_risk_index": "pr-risk-gauge-overall_risk_index",
}
STATUSES = {"pending", "passed", "failed", "blocked", "manual"}
AC_ID_RE = re.compile(r"^AC-\d{2}$")


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def esc(value):
    return (str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def extract_manifest(html):
    matches = MANIFEST_RE.findall(html)
    if len(matches) != 1:
        raise ValueError("expected exactly one pr-risk-manifest script")
    return json.loads(matches[0])


def escaped_manifest(manifest):
    payload = json.dumps(manifest, indent=2, sort_keys=True)
    return payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def manifest_tag(manifest):
    return f'<script type="application/json" id="pr-risk-manifest">{escaped_manifest(manifest)}</script>'


def replace_slot(html, slot_id, content):
    pattern = re.compile(rf'(<div id="{re.escape(slot_id)}">)(.*?)(</div>)', re.S)
    updated, count = pattern.subn(lambda match: match.group(1) + content + match.group(3), html, count=1)
    if count != 1:
        raise ValueError(f"gauge slot not found: {slot_id}")
    return updated


def ensure_manifest_script(html, manifest):
    tag = manifest_tag(manifest)
    if MANIFEST_RE.search(html):
        return MANIFEST_RE.sub(lambda match: tag, html, count=1)
    return html.replace("</body>", tag + "\n</body>")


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
        seen.add(criterion_id)
        normalized.append({
            "id": criterion_id,
            "statement": statement,
            "required": bool(raw.get("required", True)),
            "status": raw.get("status") or "pending",
            "verification": raw.get("verification") or {"type": "manual", "note": "manual evidence required"},
            "evidence": raw.get("evidence"),
            "verified_at": raw.get("verified_at"),
            "commit": raw.get("commit"),
        })
    normalized.sort(key=lambda item: item["id"])
    return normalized


def build_manifest(risk, criteria, diagram, now, head_sha, current_head_sha):
    pr = risk.get("pr") or {}
    metrics = risk["metrics"]
    bound = head_sha or pr.get("head_sha")
    if current_head_sha and bound and current_head_sha != bound:
        status = "stale"
    elif bound:
        status = "fresh"
    else:
        status = "unknown"
    return {
        "schema_version": "pr-artifact/1",
        "generated_at": now,
        "generator": "pr_artifact.py/1",
        "pr": pr,
        "risk": {
            "model_version": risk.get("model_version"),
            "failure_chance": metrics["failure_chance"]["value"],
            "potential_damage": metrics["potential_damage"]["value"],
            "overall_risk_index": metrics["overall_risk_index"]["value"],
            "verdict": risk["verdict"]["level"],
            "required_approvals": risk["verdict"]["required_approvals"],
            "requirements": risk["verdict"].get("requirements", []),
            "freshness": {"status": status, "head_sha": bound},
        },
        "change": risk.get("change") or {},
        "acceptance_criteria": criteria,
        "diagram": {
            "type": diagram.get("type"),
            "title": diagram.get("title"),
            "node_count": len(diagram.get("nodes") or []),
            "edge_count": len(diagram.get("edges") or []),
        },
        "artifact": {"template": "pr-artifact-template.html", "generator": "pr_artifact.py/1"},
    }


def gauge_svg(metric, value, label, unit, prefix):
    value = int(max(0, min(100, value)))
    digits = f"{value:03d}"
    d0, d1, d2 = (int(digit) for digit in digits)
    angle = value * 1.8 - 90
    slug = re.sub(r"[^a-zA-Z0-9_-]", "-", prefix)
    digit_texts = "".join(
        f'<text class="odo-num" x="0" y="{108 + 22 * index}">{index}</text>'
        for index in range(10)
    )
    return (
        f'<svg class="gauge" viewBox="0 0 300 165" role="img" '
        f'aria-label="{esc(label + ": " + str(value) + " " + unit)}" '
        f'data-metric="{metric}" data-value="{value}" style="--val: {value}">'
        f"<title>{esc(label + ': ' + str(value) + ' ' + unit)}</title>"
        f"<defs>"
        f'<clipPath id="clip-{slug}"><rect x="114" y="90" width="72" height="24" rx="4" /></clipPath>'
        f'<g id="arcs-{slug}">'
        f'<path d="M 45 135 A 105 105 0 0 1 255 135" fill="none" stroke="#0f172a" stroke-width="20" stroke-linecap="round" />'
        f'<path d="M 45 135 A 105 105 0 0 1 117.5 35.1" fill="none" stroke="#22c55e" stroke-width="16" />'
        f'<path d="M 117.5 35.1 A 105 105 0 0 1 211.7 50.1" fill="none" stroke="#eab308" stroke-width="16" />'
        f'<path d="M 211.7 50.1 A 105 105 0 0 1 255 135" fill="none" stroke="#ef4444" stroke-width="16" />'
        f'<rect x="114" y="90" width="72" height="24" rx="4" fill="#0f172a" stroke="#475569" stroke-width="1.5" />'
        f"</g>"
        f'<g id="digits-{slug}">{digit_texts}</g>'
        f'<g id="needle-{slug}"><polygon points="146,135 154,135 150,42" fill="#f8fafc" /></g>'
        f"</defs>"
        f'<use href="#arcs-{slug}" />'
        f'<g clip-path="url(#clip-{slug})">'
        f'<g transform="translate(126,0)"><use href="#digits-{slug}" class="digit-strip" style="--digit: {d0}" transform="translate(0, {-22 * d0})" /></g>'
        f'<g transform="translate(142,0)"><use href="#digits-{slug}" class="digit-strip" style="--digit: {d1}" transform="translate(0, {-22 * d1})" /></g>'
        f'<g transform="translate(158,0)"><use href="#digits-{slug}" class="digit-strip" style="--digit: {d2}" transform="translate(0, {-22 * d2})" /></g>'
        f'<text x="175" y="107" fill="#94a3b8" font-size="11" font-family="sans-serif" font-weight="bold" text-anchor="middle">{esc(unit)}</text>'
        f"</g>"
        f'<g class="needle" transform="rotate({angle} 150 135)" style="--val: {value}"><use href="#needle-{slug}" /></g>'
        f'<circle cx="150" cy="135" r="10" fill="#334155" stroke="#f8fafc" stroke-width="2.5" />'
        f"</svg>"
    )


def arrow_marker(definition_id):
    return (
        f'<marker id="{definition_id}" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
        f'<path d="M0,0 L0,6 L6,3 z" fill="#94a3b8" /></marker>'
    )


def change_fill(change):
    return {
        "added": "#14532d",
        "modified": "#7c2d12",
        "removed": "#7f1d1d",
        "unchanged": "#1e293b",
    }.get(change, "#1e293b")


def change_stroke(change):
    return {
        "added": "#22c55e",
        "modified": "#f97316",
        "removed": "#ef4444",
        "unchanged": "#64748b",
    }.get(change, "#64748b")


def flow_svg(diagram):
    nodes = diagram.get("nodes") or []
    edges = diagram.get("edges") or []
    if len(nodes) > 12 or len(edges) > 20:
        raise ValueError("flow diagram exceeds 12 nodes or 20 edges")
    positions = {}
    for index, node in enumerate(nodes[:12]):
        positions[node["id"]] = (120, 40 + index * 100)
    height = 40 + max(1, len(nodes)) * 100 + 80
    parts = [
        f'<svg viewBox="0 0 700 {height}" role="img" aria-label="{esc(diagram.get("title") or "Flow diagram")}">',
        f"<defs>{arrow_marker('flow-arrow')}</defs>",
    ]
    for edge in edges:
        if edge["from"] not in positions or edge["to"] not in positions:
            raise ValueError(f"edge endpoint not found: {edge.get('from')} -> {edge.get('to')}")
        x1, y1 = positions[edge["from"]]
        x2, y2 = positions[edge["to"]]
        if y2 == y1 + 100:
            parts.append(
                f'<line x1="{x1 + 130}" y1="{y1 + 60}" x2="{x2 + 130}" y2="{y2 - 8}" '
                f'stroke="#94a3b8" stroke-width="2" marker-end="url(#flow-arrow)" />'
            )
        else:
            parts.append(
                f'<path d="M {x1 + 130} {y1 + 60} L {x1 + 360} {y1 + 60} L {x2 + 130} {y2 - 8}" '
                f'fill="none" stroke="#64748b" stroke-width="2" stroke-dasharray="6 4" marker-end="url(#flow-arrow)" />'
            )
        if edge.get("label"):
            parts.append(
                f'<text x="{x1 + 240}" y="{y1 + 52}" font-size="11" fill="#cbd5e1">{esc(edge["label"])}</text>'
            )
    for node in nodes:
        x, y = positions[node["id"]]
        change = node.get("change", "unchanged")
        parts.append(
            f'<rect x="{x}" y="{y}" width="260" height="60" rx="10" '
            f'fill="{change_fill(change)}" stroke="{change_stroke(change)}" stroke-width="2" />'
        )
        parts.append(
            f'<text x="{x + 130}" y="{y + 25}" text-anchor="middle" fill="#f8fafc" '
            f'font-size="14" font-weight="bold">{esc(node.get("label", node["id"]))}</text>'
        )
        parts.append(
            f'<text x="{x + 130}" y="{y + 45}" text-anchor="middle" fill="#cbd5e1" '
            f'font-size="11">{esc(change)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def sequence_svg(diagram):
    nodes = diagram.get("nodes") or []
    edges = diagram.get("edges") or []
    if len(nodes) > 8 or len(edges) > 24:
        raise ValueError("sequence diagram exceeds 8 participants or 24 messages")
    participant_ids = [node["id"] for node in nodes]
    if len(set(participant_ids)) != len(participant_ids):
        raise ValueError("duplicate participant ids")
    positions = {participant_id: 140 + index * 140 for index, participant_id in enumerate(participant_ids)}
    height = 180 + len(edges) * 50 + 40
    parts = [
        f'<svg viewBox="0 0 {max(400, 140 + len(nodes) * 140)} {height}" role="img" '
        f'aria-label="{esc(diagram.get("title") or "Sequence diagram")}">',
        f"<defs>{arrow_marker('sequence-arrow')}</defs>",
    ]
    for node in nodes:
        x = positions[node["id"]]
        parts.append(
            f'<rect x="{x - 60}" y="20" width="120" height="40" rx="8" fill="#1e293b" '
            f'stroke="#64748b" stroke-width="1.5" />'
        )
        parts.append(
            f'<text x="{x}" y="45" text-anchor="middle" fill="#f8fafc" font-size="12" '
            f'font-weight="bold">{esc(node.get("label", node["id"]))}</text>'
        )
        parts.append(
            f'<line x1="{x}" y1="60" x2="{x}" y2="{height - 20}" stroke="#475569" '
            f'stroke-width="1.5" stroke-dasharray="4 4" />'
        )
    for index, edge in enumerate(edges[:24]):
        if edge["from"] not in positions or edge["to"] not in positions:
            raise ValueError(f"message endpoint not found: {edge.get('from')} -> {edge.get('to')}")
        y = 120 + index * 50
        x1 = positions[edge["from"]]
        x2 = positions[edge["to"]]
        parts.append(
            f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#94a3b8" '
            f'stroke-width="2" marker-end="url(#sequence-arrow)" />'
        )
        if edge.get("label"):
            parts.append(
                f'<text x="{(x1 + x2) / 2}" y="{y - 6}" text-anchor="middle" fill="#cbd5e1" '
                f'font-size="11">{esc(edge["label"])}</text>'
            )
    parts.append("</svg>")
    return "".join(parts)


def before_after_svg(diagram):
    nodes = diagram.get("nodes") or []
    edges = diagram.get("edges") or []
    if len(nodes) > 12 or len(edges) > 20:
        raise ValueError("before/after diagram exceeds 12 nodes or 20 edges")
    with_phase = [node for node in nodes if node.get("phase")]
    if with_phase:
        phases = {"before": [node for node in nodes if node.get("phase") == "before"],
                  "after": [node for node in nodes if node.get("phase") == "after"]}
    else:
        phases = {"before": [dict(node, phase="before") for node in nodes],
                  "after": [dict(node, phase="after") for node in nodes]}
    positions = {}
    for phase, phase_nodes in phases.items():
        for index, node in enumerate(phase_nodes[:12]):
            x = 80 if phase == "before" else 420
            positions[(phase, node["id"])] = (x, 60 + index * 100)
    height = 60 + max(1, len(nodes)) * 100 + 100
    parts = [
        f'<svg viewBox="0 0 820 {height}" role="img" '
        f'aria-label="{esc(diagram.get("title") or "Before/after diagram")}">',
        f"<defs>{arrow_marker('ba-arrow')}</defs>",
    ]
    for phase, label in (("before", "Before"), ("after", "After")):
        parts.append(
            f'<text x="210" y="35" text-anchor="middle" fill="#94a3b8" font-size="14" '
            f'font-weight="bold">{label}</text>'
        )
    for edge in edges:
        phase = edge.get("phase")
        candidates = [phase] if phase else ["before", "after"]
        for candidate in candidates:
            if edge["from"] not in [node["id"] for node in phases[candidate]]:
                continue
            if edge["to"] not in [node["id"] for node in phases[candidate]]:
                continue
            x1, y1 = positions[(candidate, edge["from"])]
            x2, y2 = positions[(candidate, edge["to"])]
            if y2 == y1 + 100:
                parts.append(
                    f'<line x1="{x1 + 130}" y1="{y1 + 60}" x2="{x2 + 130}" y2="{y2 - 8}" '
                    f'stroke="#94a3b8" stroke-width="2" marker-end="url(#ba-arrow)" />'
                )
            else:
                parts.append(
                    f'<path d="M {x1 + 130} {y1 + 60} L {x1 + 320} {y1 + 60} '
                    f'L {x2 + 130} {y2 - 8}" fill="none" stroke="#64748b" stroke-width="2" '
                    f'stroke-dasharray="6 4" marker-end="url(#ba-arrow)" />'
                )
    for phase, phase_nodes in phases.items():
        for node in phase_nodes[:12]:
            x, y = positions[(phase, node["id"])]
            change = node.get("change", "unchanged")
            parts.append(
                f'<rect x="{x}" y="{y}" width="260" height="60" rx="10" '
                f'fill="{change_fill(change)}" stroke="{change_stroke(change)}" stroke-width="2" />'
            )
            parts.append(
                f'<text x="{x + 130}" y="{y + 25}" text-anchor="middle" fill="#f8fafc" '
                f'font-size="14" font-weight="bold">{esc(node.get("label", node["id"]))}</text>'
            )
    parts.append(
        f'<line x1="360" y1="80" x2="360" y2="{height - 60}" stroke="#64748b" '
        f'stroke-width="2" stroke-dasharray="6 4" marker-start="url(#ba-arrow)" />'
    )
    parts.append("</svg>")
    return "".join(parts)


def diagram_svg(diagram):
    kind = diagram.get("type")
    if kind == "flow":
        return flow_svg(diagram)
    if kind == "sequence":
        return sequence_svg(diagram)
    if kind == "before-after":
        return before_after_svg(diagram)
    raise ValueError(f"unsupported diagram type: {kind!r}")


def factors_html(risk):
    factors = risk.get("factors") or []
    if not factors:
        return "<li>No factors were declared.</li>"
    return "".join(
        f"<li><strong>{esc(factor.get('id', ''))}</strong> — {esc(factor.get('metric', ''))} "
        f"— impact {esc(factor.get('impact', ''))} — {esc(factor.get('evidence', ''))}</li>"
        for factor in factors[:5]
    )


def acceptance_summary(criteria):
    if not criteria:
        return "<p>No acceptance criteria were supplied with this artifact.</p>"
    required = [item for item in criteria if item.get("required")]
    satisfied = [item for item in required if item.get("status") in {"passed", "manual"}]
    failed = [item for item in required if item.get("status") in {"failed", "blocked"}]
    pending = [item for item in required if item.get("status") == "pending"]
    parts = [f"<p>Required: {len(satisfied)}/{len(required)} satisfied.</p>"]
    if failed:
        parts.append("<p>Failed: " + ", ".join(item["id"] for item in failed) + "</p>")
    if pending:
        parts.append("<p>Pending: " + ", ".join(item["id"] for item in pending) + "</p>")
    parts.append("<ul>" + "".join(
        f"<li>{esc(item['id'])} [{esc(item.get('status', 'pending'))}] — {esc(item.get('statement', ''))}</li>"
        for item in criteria
    ) + "</ul>")
    return "".join(parts)


def review_notes(risk, criteria):
    items = []
    unknown = [factor for factor in risk.get("factors") or [] if "unknown" in factor.get("evidence", "")]
    if unknown:
        items.append("<li>Unknowns: " + "; ".join(esc(factor.get("evidence", "")) for factor in unknown) + "</li>")
    open_items = [item for item in criteria if item.get("status") in {"pending", "failed", "blocked"}]
    if open_items:
        items.append("<li>Open acceptance criteria: " + ", ".join(item["id"] for item in open_items) + "</li>")
    else:
        items.append("<li>All acceptance criteria are satisfied or explicitly waived.</li>")
    items.append("<li>Review the diff and the architectural diagram before merging.</li>")
    return "<ul>" + "".join(items) + "</ul>"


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


def render_body(template, manifest, risk, diagram, criteria):
    metrics = manifest["risk"]
    values = {
        "TITLE": (manifest.get("pr") or {}).get("title") or "Pull request",
        "PR_META": (
            f"Branch: {(manifest.get('pr') or {}).get('head', 'unknown')} · "
            f"Base: {(manifest.get('pr') or {}).get('base', 'unknown')} · "
            f"Commit: {(manifest.get('pr') or {}).get('head_sha', 'unknown')[:7]} · "
            f"Generated: {manifest['generated_at']}"
        ),
        "FRESHNESS_CLASS": manifest["risk"]["freshness"]["status"],
        "FRESHNESS_TEXT": (
            f"{manifest['risk']['freshness']['status'].upper()} · "
            f"{(manifest['risk']['freshness']['head_sha'] or 'unknown')[:7]}"
        ),
        "FAILURE_SUB": f"{metrics['failure_chance']}% chance of failure",
        "DAMAGE_SUB": f"{metrics['potential_damage']} relative impact points",
        "OVERALL_SUB": f"{metrics['overall_risk_index']}% overall index",
        "FAILURE_VALUE": f"{metrics['failure_chance']}%",
        "DAMAGE_VALUE": f"{metrics['potential_damage']} pts",
        "OVERALL_VALUE": f"{metrics['overall_risk_index']}%",
        "FAILURE_READING": reading(metrics["failure_chance"], "failure"),
        "DAMAGE_READING": reading(metrics["potential_damage"], "damage"),
        "OVERALL_READING": reading(metrics["overall_risk_index"], "failure"),
        "VERDICT_LABEL": metrics["verdict"].upper(),
        "REQUIRED_APPROVALS": str(metrics["required_approvals"]),
        "FRESHNESS_STATUS": metrics["freshness"]["status"].upper(),
        "FRESHNESS_SHA": (metrics["freshness"]["head_sha"] or "unknown")[:7],
        "FACTORS": factors_html(risk),
        "DIAGRAM_NOTE": (
            f"Diagram: {diagram.get('type')} — {diagram.get('title', 'Change')}. "
            f"{len(diagram.get('nodes') or [])} nodes, {len(diagram.get('edges') or [])} edges. "
            "Changed elements are highlighted."
        ),
        "AC_SUMMARY": acceptance_summary(criteria),
        "REVIEW_NOTES": review_notes(risk, criteria),
        "SCHEMA_VERSION": manifest["schema_version"],
        "MODEL_VERSION": metrics["model_version"],
        "GENERATOR": manifest["generator"],
        "COMMIT": ((manifest.get("pr") or {}).get("head_sha") or "unknown")[:7],
        "GENERATED_AT": manifest["generated_at"],
        "MANIFEST_JSON_ESCAPED": escaped_manifest(manifest),
    }

    output = template
    for key, value in values.items():
        output = output.replace("{{" + key + "}}", str(value))
    output = replace_slot(output, GAUGE_SLOTS["failure_chance"], gauge_svg(
        "failure_chance", metrics["failure_chance"], "Failure Chance", "%", "failure"
    ))
    output = replace_slot(output, GAUGE_SLOTS["potential_damage"], gauge_svg(
        "potential_damage", metrics["potential_damage"], "Potential Damage", "pts", "damage"
    ))
    output = replace_slot(output, GAUGE_SLOTS["overall_risk_index"], gauge_svg(
        "overall_risk_index", metrics["overall_risk_index"], "Overall Risk Index", "%", "overall"
    ))
    output = replace_slot(output, "pr-risk-diagram-slot", diagram_svg(diagram))
    output = ensure_manifest_script(output, manifest)
    leftover = sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}", output)))
    if leftover:
        raise ValueError("unreplaced template tokens: " + ", ".join(leftover))
    return output


class ExternalResources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.problems = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"script", "img", "link", "source"}:
            url = attributes.get("src") or attributes.get("href")
            if url and re.match(r"^(https?:)?//", url):
                self.problems.append(f"external {tag} resource: {url}")


def test_artifact(html, manifest, head_sha=None, require_fresh=False):
    problems = []
    if len(MANIFEST_RE.findall(html)) != 1:
        problems.append("expected exactly one pr-risk-manifest script")
    for metric, slot in GAUGE_SLOTS.items():
        match = re.search(rf'<div id="{slot}">(.*?)</div>', html, re.S)
        if not match:
            problems.append(f"missing gauge slot: {slot}")
            continue
        value_match = re.search(r'data-value="(\d+)"', match.group(1))
        expected = manifest["risk"][metric]
        if not value_match:
            problems.append(f"missing gauge value: {slot}")
        elif int(value_match.group(1)) != expected:
            problems.append(f"gauge mismatch: {slot} has {value_match.group(1)}, manifest has {expected}")
    if not re.search(r'id="pr-risk-diagram-slot"[^>]*>\s*<svg', html, re.S):
        problems.append("diagram slot is empty")
    checker = ExternalResources()
    checker.feed(html)
    problems.extend(checker.problems)
    freshness = manifest["risk"]["freshness"]
    if head_sha and freshness.get("head_sha") != head_sha:
        problems.append(f"stale: manifest head {freshness.get('head_sha')} != current {head_sha}")
    if require_fresh and freshness.get("status") != "fresh":
        problems.append(f"not fresh: {freshness.get('status')}")
    for required_id in ("pr-risk-freshness", "pr-risk-metrics", "pr-risk-diagram-slot",
                       "pr-risk-factors", "pr-risk-acceptance", "pr-risk-manifest"):
        if f'id="{required_id}"' not in html:
            problems.append(f"missing id: {required_id}")
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 1
    print("artifact ok")
    return 0


def build_create(args):
    risk = load_json(args.risk)
    diagram = load_json(args.diagram) if args.diagram else risk.get("diagram")
    if not isinstance(diagram, dict) or not diagram.get("nodes"):
        raise ValueError("diagram is required and must contain nodes")
    criteria = normalize_criteria(load_json(args.criteria)) if args.criteria else []
    now = args.now or now_utc()
    head_sha = args.head_sha or (risk.get("pr") or {}).get("head_sha")
    manifest = build_manifest(risk, criteria, diagram, now, head_sha, args.current_head_sha)
    template = Path(args.template).read_text(encoding="utf-8") if args.template else DEFAULT_TEMPLATE.read_text(encoding="utf-8")
    body = render_body(template, manifest, risk, diagram, criteria)
    Path(args.out).write_text(body, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


def build_read(args):
    html = Path(args.body).read_text(encoding="utf-8")
    manifest = extract_manifest(html)
    if args.format == "json":
        print(json.dumps(manifest, indent=2))
        return 0
    print(f"PR #{manifest['pr'].get('number')}: {manifest['pr'].get('title')}")
    print(f"Risk: {manifest['risk']['verdict']} ({manifest['risk']['overall_risk_index']}%)")
    print(f"Freshness: {manifest['risk']['freshness']['status']} {manifest['risk']['freshness']['head_sha']}")
    print(f"Diagram: {manifest['diagram']['type']} — {manifest['diagram'].get('title')}")
    return None


def build_update(args):
    old_html = Path(args.body).read_text(encoding="utf-8")
    old = extract_manifest(old_html)
    risk = load_json(args.risk)
    diagram = load_json(args.diagram) if args.diagram else None
    if not diagram or not diagram.get("nodes"):
        raise ValueError("update requires a diagram with nodes")
    if args.criteria:
        criteria = normalize_criteria(load_json(args.criteria))
    else:
        criteria = old.get("acceptance_criteria") or []
    now = args.now or now_utc()
    head_sha = args.head_sha or old.get("pr", {}).get("head_sha") or (risk.get("pr") or {}).get("head_sha")
    manifest = build_manifest(risk, criteria, diagram, now, head_sha, args.current_head_sha)
    template = Path(args.template).read_text(encoding="utf-8") if args.template else DEFAULT_TEMPLATE.read_text(encoding="utf-8")
    output = render_body(template, manifest, risk, diagram, criteria)
    Path(args.out or args.body).write_text(output, encoding="utf-8")
    print(f"wrote {args.out or args.body}")
    return 0


def build_test(args):
    html = Path(args.body).read_text(encoding="utf-8")
    manifest = extract_manifest(html)
    head_sha = args.head_sha or manifest["risk"]["freshness"].get("head_sha")
    return test_artifact(html, manifest, head_sha=head_sha, require_fresh=args.require_fresh)


def build_delete(args):
    path = Path(args.body)
    if not path.exists():
        print(f"error: not found: {path}", file=sys.stderr)
        return 2
    body = path.read_text(encoding="utf-8")
    if 'id="pr-risk-manifest"' not in body and not args.force:
        print("error: file does not look like a generated PR artifact; use --force", file=sys.stderr)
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
    create.add_argument("--diagram")
    create.add_argument("--criteria")
    create.add_argument("--out", required=True)
    create.add_argument("--template", default=None)
    create.add_argument("--now")
    create.add_argument("--head-sha")
    create.add_argument("--current-head-sha")
    create.set_defaults(func=build_create)

    read = sub.add_parser("read")
    read.add_argument("body")
    read.add_argument("--format", choices=["json", "table"], default="table")
    read.set_defaults(func=build_read)

    update = sub.add_parser("update")
    update.add_argument("body")
    update.add_argument("--risk", required=True)
    update.add_argument("--diagram", required=True)
    update.add_argument("--criteria")
    update.add_argument("--out")
    update.add_argument("--template", default=None)
    update.add_argument("--now")
    update.add_argument("--head-sha")
    update.add_argument("--current-head-sha")
    update.set_defaults(func=build_update)

    test = sub.add_parser("test")
    test.add_argument("body")
    test.add_argument("--head-sha")
    test.add_argument("--require-fresh", action="store_true")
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
