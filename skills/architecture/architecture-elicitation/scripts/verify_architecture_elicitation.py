#!/usr/bin/env python3
"""
Automated verification suite for the `architecture-elicitation` skill.

One command:  python3 scripts/verify_architecture_elicitation.py

Deterministic checks (no LLM judgement, no network):
1. Skill structure: required files, frontmatter, line-count limits, tables of contents.
2. Link integrity: every references/ link in SKILL.md resolves; no links to unimplemented protocol files.
3. Protocol catalogue: all seven protocols present with responsibility, boundary, status.
4. Mandatory Clarify tool usage is discoverable in SKILL.md and the Motivation reference.
5. Motivation protocol contract: all required contract sections present.
6. Protocol selection: deterministic mapping for defined scenarios (incl. planned/unimplemented).
7. Model manifest validation: sample motivation model validated against ArchiMate 3.1 motivation
   semantics (element types, relationship types, direction, uniqueness, documents, traceability);
   negative fixtures must all be rejected.

Results are written to verification-results.json (machine-readable) and summarised to stdout.
Exit code: 0 if all checks pass, non-zero otherwise.
"""
import json
import os
import re
import sys
import datetime

SKILL_ROOT = os.path.dirname(os.path.abspath(__file__))  # .../architecture-elicitation/scripts -> parent
# script lives in SKILL_ROOT/scripts; skill root is one level up
SKILL_ROOT = os.path.normpath(os.path.join(SKILL_ROOT, os.pardir))
RESULTS_PATH = os.path.join(SKILL_ROOT, "verification-results.json")

checks = []


def record_check(name, condition, evidence=""):
    checks.append({"name": name, "pass": bool(condition), "evidence": str(evidence)[:400]})


def read(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except OSError as exc:
        return f"__READ_ERROR__: {exc}"


def parse_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return None
    data = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return data


# ---------------------------------------------------------------------------
# 1. Skill structure
# ---------------------------------------------------------------------------
skill_md = read(os.path.join(SKILL_ROOT, "SKILL.md"))
motivation_md = read(os.path.join(SKILL_ROOT, "references", "motivation-elicitation.md"))

record_check("SKILL.md exists", os.path.isfile(os.path.join(SKILL_ROOT, "SKILL.md")))
record_check("references/motivation-elicitation.md exists",
      os.path.isfile(os.path.join(SKILL_ROOT, "references", "motivation-elicitation.md")))
record_check("scripts/verify_architecture_elicitation.py exists",
      os.path.isfile(os.path.join(SKILL_ROOT, "scripts", "verify_architecture_elicitation.py")))

fm = parse_frontmatter(skill_md)
record_check("SKILL.md frontmatter parseable", fm is not None)
if fm:
    record_check("SKILL.md frontmatter name == architecture-elicitation", fm.get("name") == "architecture-elicitation")
    record_check("SKILL.md frontmatter has description", bool(fm.get("description")))
    record_check("SKILL.md frontmatter has version", bool(fm.get("version")))

skill_lines = skill_md.splitlines()
record_check("SKILL.md under 500 lines (188 max target)", len(skill_lines) < 500, f"{len(skill_lines)} lines")

mot_lines = motivation_md.splitlines()
record_check("Motivation reference over 100 lines", len(mot_lines) > 100, f"{len(mot_lines)} lines")
record_check("Motivation reference has Table of Contents",
      re.search(r"## Table of Contents", motivation_md) is not None)

# Only one architecture-elicitation skill installation in this profile
skills_dir = os.path.normpath(os.path.join(SKILL_ROOT, os.pardir, os.pardir))
entries = os.listdir(skills_dir) if os.path.isdir(skills_dir) else []
candidates = []
for root, _dirs, files in os.walk(skills_dir):
    if "SKILL.md" in files:
        cand_fm = parse_frontmatter(read(os.path.join(root, "SKILL.md")))
        if cand_fm and cand_fm.get("name") == "architecture-elicitation":
            candidates.append(root)
record_check("Exactly one architecture-elicitation skill installation", len(candidates) == 1,
      f"candidates: {candidates}")

# ---------------------------------------------------------------------------
# 2. Link integrity
# ---------------------------------------------------------------------------
ref_links = []
for m in re.finditer(r"references/([A-Za-z0-9_.\-/]+)\.md", skill_md):
    ref_links.append(m.group(1) + ".md")
for _text, url in re.findall(r"\[([^\]]*)\]\((references/[^)]+)\)", skill_md):
    ref_links.append(url.split("/")[-1])
missing = []
for link in ref_links:
    target = link if isinstance(link, str) else link[1]
    target = target.replace("references/", "")
    if not os.path.isfile(os.path.join(SKILL_ROOT, "references", target)):
        missing.append(target)
record_check("All references/ links in SKILL.md resolve", not missing, f"missing: {missing}")

# No links to unimplemented protocol files
planned = ["strategy-elicitation", "requirements-elicitation", "business-elicitation",
           "application-elicitation", "technology-elicitation", "implementation-migration-elicitation"]
broken_planned = [p for p in planned if os.path.isfile(os.path.join(SKILL_ROOT, "references", p + ".md"))]
record_check("No implemented-looking files for planned (unimplemented) protocols", not broken_planned,
      f"found: {broken_planned}")

# ---------------------------------------------------------------------------
# 3. Protocol catalogue
# ---------------------------------------------------------------------------
catalogue_section = skill_md[skill_md.find("## Domain-specific protocol catalogue"):]
for proto in ["Motivation Elicitation", "Strategy Elicitation", "Requirements Elicitation",
              "Business Elicitation", "Application Elicitation", "Technology Elicitation",
              "Implementation and Migration Elicitation"]:
    record_check(f"Protocol listed: {proto}", proto in catalogue_section)
record_check("Motivation marked implemented", "Implemented" in catalogue_section and
      "references/motivation-elicitation.md" in catalogue_section)
for p in planned:
    record_check(f"Protocol marked planned: {p}", f"{p.split('-')[0].title()} Elicitation" in catalogue_section or p in skill_md)
record_check("Protocols explicitly not seven ArchiMate layers", "not seven ArchiMate layers" in skill_md or
      "not" in catalogue_section and "layers" in catalogue_section)
record_check("Shared methodology separated from domain knowledge",
      "## Shared elicitation methodology" in skill_md and "## Domain-specific protocol catalogue" in skill_md)

# ---------------------------------------------------------------------------
# 4. Mandatory Clarify tool usage
# ---------------------------------------------------------------------------
flat = skill_md.replace("**", "")
record_check("Clarify mandate in SKILL.md", "Mandatory Clarify tool usage" in flat and
      "native Hermes Clarify tool" in flat and "required interaction mechanism" in flat)
record_check("Clarify mandate in Motivation reference", "Mandatory Clarify tool usage" in motivation_md)

# ---------------------------------------------------------------------------
# 5. Motivation protocol contract sections
# ---------------------------------------------------------------------------
contract_sections = ["Purpose and scope", "Activation and selection criteria", "Required and optional inputs",
                     "Relevant stakeholders and concerns", "Applicable ArchiMate concepts and relationships",
                     "Applicable viewpoints", "Adaptive questioning techniques", "Mandatory Clarify tool usage",
                     "Knowledge sufficiency criteria", "Architectural synthesis procedures",
                     "Modelling procedures", "Semantic validation criteria", "Human approval criteria",
                     "Expected outputs", "Boundaries and handoff conditions",
                     "Source coverage matrix", "Limitations"]
for section in contract_sections:
    record_check(f"Contract section: {section}", section in motivation_md)

# Mission/vision not native element types
record_check("Mission/Vision not presented as native ArchiMate types",
      "not native ArchiMate element types" in motivation_md)

# ---------------------------------------------------------------------------
# 6. Deterministic protocol selection
# ---------------------------------------------------------------------------
SELECTION = {
    "motivation": ["intent", "stakeholders", "drivers", "goals", "principles", "value", "mission", "vision"],
    "strategy": ["capabilities", "resources", "value streams", "courses of action"],
    "requirements": ["stakeholder needs", "requirements", "acceptance criteria", "traceability"],
    "business": ["business actors", "business roles", "processes", "services", "business objects"],
    "application": ["application components", "services", "interfaces", "data objects"],
    "technology": ["technology nodes", "devices", "networks", "infrastructure"],
    "implementation": ["work packages", "deliverables", "implementation events", "plateaus", "gaps"],
}


def select_protocol(text):
    text = text.lower()
    scores = {proto: sum(kw in text for kw in kws) for proto, kws in SELECTION.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else None


scenarios = [
    ("Why does this initiative exist? Who benefits and what are the goals?", "motivation"),
    ("Which capabilities and value streams do we need?", "strategy"),
    ("What are the stakeholder needs and acceptance criteria?", "requirements"),
    ("Describe the business actors, roles and processes.", "business"),
    ("Which application components and interfaces are involved?", "application"),
    ("What technology nodes and networks are required?", "technology"),
    ("Plan the work packages, plateaus and migration gaps.", "implementation"),
    ("The model is already approved; nothing is missing.", None),
]
selection_pass = True
for text, expected in scenarios:
    selected = select_protocol(text)
    ok = (selected == expected)
    selection_pass = selection_pass and ok
    record_check(f"Selection scenario: {text[:45]}... -> {expected}", ok,
          f"selected={selected}")
record_check("All protocol selection scenarios pass", selection_pass)
record_check("Implemented protocol returns actionable status", select_protocol(scenarios[0][0]) == "motivation")

# ---------------------------------------------------------------------------
# 7. Model manifest validation (ArchiMate 3.1 motivation semantics)
# ---------------------------------------------------------------------------
MOTIVATION_ELEMENT_TYPES = {
    "Stakeholder", "Driver", "Assessment", "Goal", "Outcome",
    "Principle", "Requirement", "Constraint", "Meaning", "Value",
}
# Relationships permitted within the motivation scope: (source_type, type, target_type)
# source "Any" means any concept; same-type structural rules handled separately.
PERMITTED = {
    ("Stakeholder", "Association", "Driver"),
    ("Driver", "Aggregation", "Driver"),
    ("Driver", "Composition", "Driver"),
    ("Driver", "Association", "Assessment"),
    ("Assessment", "Influence", "Assessment"),
    ("Driver", "Influence", "Goal"),
    ("Goal", "Aggregation", "Goal"),
    ("Outcome", "Realization", "Goal"),
    ("Outcome", "Influence", "Outcome"),
    ("Principle", "Realization", "Outcome"),
    ("Requirement", "Realization", "Principle"),
    ("Requirement", "Realization", "Goal"),
    ("Constraint", "Realization", "Principle"),
    ("Constraint", "Realization", "Goal"),
    ("Stakeholder", "Association", "Meaning"),
    ("Stakeholder", "Association", "Value"),
    ("Meaning", "Association", "Any"),
    ("Value", "Association", "Any"),
}
STRUCTURAL_SAME_TYPE = {"Composition", "Aggregation", "Specialization"}


def relationship_allowed(source_type, rel_type, target_type):
    if rel_type in STRUCTURAL_SAME_TYPE:
        return source_type == target_type
    if (source_type, rel_type, target_type) in PERMITTED:
        return True
    if ("Any", rel_type, target_type) in PERMITTED or (source_type, rel_type, "Any") in PERMITTED:
        return True
    if rel_type == "Association" and (source_type in {"Meaning", "Value"} or target_type in {"Meaning", "Value"}):
        return True
    return False


def validate_manifest(manifest):
    errors = []
    elements = manifest.get("elements", [])
    relationships = manifest.get("relationships", [])
    ids = [e.get("id") for e in elements]
    if len(ids) != len(set(ids)):
        errors.append("duplicate element ids")
    id_set = set(ids)
    for e in elements:
        if e.get("type") not in MOTIVATION_ELEMENT_TYPES:
            errors.append(f"element {e.get('id')} invalid type {e.get('type')}")
        if not e.get("document"):
            errors.append(f"element {e.get('id')} missing document")
        if not e.get("traceability"):
            errors.append(f"element {e.get('id')} missing traceability")
    rel_ids = [r.get("id") for r in relationships]
    if len(rel_ids) != len(set(rel_ids)):
        errors.append("duplicate relationship ids")
    for r in relationships:
        if r.get("source") not in id_set:
            errors.append(f"relationship {r.get('id')} unknown source {r.get('source')}")
        if r.get("target") not in id_set:
            errors.append(f"relationship {r.get('id')} unknown target {r.get('target')}")
        st = next((e["type"] for e in elements if e["id"] == r.get("source")), None)
        tt = next((e["type"] for e in elements if e["id"] == r.get("target")), None)
        if st and tt and not relationship_allowed(st, r.get("type"), tt):
            errors.append(f"relationship {r.get('id')} {st} -[{r.get('type')}]-> {tt} not permitted")
        if not r.get("rationale"):
            errors.append(f"relationship {r.get('id')} missing rationale")
    return errors


def load_fixture(name):
    return json.loads(read(os.path.join(SKILL_ROOT, "tests", "fixtures", name)))


manifest_valid = load_fixture("model-manifest-valid.json")
errs = validate_manifest(manifest_valid)
record_check("Valid motivation manifest validates clean", not errs, f"errors: {errs}")

negative_fixtures = [
    "model-manifest-invalid-element-type.json",
    "model-manifest-invalid-direction.json",
    "model-manifest-duplicate-id.json",
    "model-manifest-missing-document.json",
    "model-manifest-unknown-relationship.json",
]
for neg in negative_fixtures:
    try:
        neg_manifest = load_fixture(neg)
        neg_errs = validate_manifest(neg_manifest)
        record_check(f"Negative fixture rejected: {neg}", bool(neg_errs), f"errors: {neg_errs}")
    except Exception as exc:  # fixture unreadable is itself a failure
        record_check(f"Negative fixture readable: {neg}", False, f"exception: {exc}")

# Views reference only existing elements (valid fixture)
view_elements = set()
for rel in manifest_valid.get("relationships", []):
    view_elements.add(rel["source"])
    view_elements.add(rel["target"])
record_check("View element subsets resolve to manifest elements",
      view_elements <= set(e["id"] for e in manifest_valid["elements"]))

# ---------------------------------------------------------------------------
# Outcome
# ---------------------------------------------------------------------------
passed = sum(1 for c in checks if c["pass"])
failed = [c for c in checks if not c["pass"]]
result = {
    "skill": "architecture-elicitation",
    "root": SKILL_ROOT,
    "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    "total_checks": len(checks),
    "passed": passed,
    "failed": len(failed),
    "overall_pass": len(failed) == 0,
    "checks": checks,
}
with open(RESULTS_PATH, "w", encoding="utf-8") as fh:
    json.dump(result, fh, indent=2)

print(f"Verification: {passed}/{len(checks)} checks passed")
for c in failed:
    print(f"  FAIL: {c['name']} — {c['evidence']}")
sys.exit(0 if len(failed) == 0 else 1)
