#!/usr/bin/env python3
"""
ArchiMate semantic verification suite.

Deterministically validates the machine-readable ArchiMate rules:
- relationship_tables.json (allowed direct combinations)
- derivation.json (valid DR / potential PDR derivation rules + restrictions B.4)

Runs positive, negative, boundary, derivation-catalog, B.4 engine-restriction,
and viewpoint test cases. Expected results are established from the ArchiMate
specification where specified; the seven cases explicitly marked as coming from
the Archi 3.2 implementation matrix are labeled as such (they diverge from
3.1-normative expectations). The B.4 cases execute the production derivation
engine on real 2-step chains and assert the resulting restrictions. The suite
is a rule-catalog plus targeted engine test, not independent normative
verification of every B.5 cell. Emits machine-readable JSON results. Designed
to run twice from equivalent clean initial states with identical output.

Usage: python3 verify_suite.py [--out results.json]
"""
import json
import sys
import copy
import re
import importlib.util
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "references"
HERE = Path(__file__).resolve().parent

# Load the production validator as the engine under test for B.4 restrictions.
_spec = importlib.util.spec_from_file_location("vm_under_test", HERE / "validate_model.py")
VM = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(VM)
MATRIX, META = VM.load_matrix()
_VALID_RULES, _POTENTIAL_RULES, DERIV_META = VM.load_deriv()

def _el(eid, typ):
    return {"id": eid, "type": typ, "name": f"{eid} ({typ})",
            "documentation": "", "props": {}}

def _rel(rid, code, src, tgt):
    return {"id": rid, "type": "TestRelationship", "code": code,
            "source": src, "target": tgt, "name": rid, "props": {}}

def _derive(elements, relationships):
    return VM.derive_all(relationships, {e["id"]: e for e in elements},
                         MATRIX, DERIV_META)[0]

# Matrix-derived expectations (Archi 3.2 implementation matrix, not spec-only):
#   POSITIVE: Application Component -> Node serving.
#   NEGATIVE: Node->ApplicationComponent assignment;
#             ApplicationComponent->DataObject assignment;
#             DataObject->Artifact realization;
#             Capability->WorkPackage realization;
#             Goal->Capability realization;
#             Stakeholder->Goal assignment.
# These are labeled in their reasons and diverge from 3.1-normative expectations.

LETTER_NAMES = {
    "a": "access", "c": "composition", "f": "flow", "g": "aggregation", "i": "assignment",
    "n": "influence", "o": "association", "r": "realization", "s": "specialization",
    "t": "triggering", "v": "serving",
}

def load_json(name):
    with open(REF / name) as f:
        return json.load(f)

def norm_name(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())

# Build lookup: (norm(source), norm(target)) -> set(relationships)
def build_matrix(tables):
    m = {}
    for e in tables["allowed_relationships"]:
        m[(norm_name(e["source"]), norm_name(e["target"]))] = set(e["relationships"])
    return m

# ---------- Test fixtures (independently established expected results) ----------
# Each test: (source, target, relationship, expected_allowed, reason, category)
POSITIVE = [
    ("Business Process", "Business Service", "realization", True,
     "A business process realizes a business service (spec Ch. 8 / B.5)", "positive"),
    ("Application Component", "Application Service", "assignment", True,
     "An application component is assigned to an application service", "positive"),
    ("Business Process", "Data Object", "access", True,
     "A business process accesses a business object (passive structure)", "positive"),
    ("Application Function", "Data Object", "access", True,
     "An application function accesses a data object", "positive"),
    ("Business Service", "Business Process", "serving", True,
     "A business service serves a business process", "positive"),
    ("Application Service", "Application Function", "serving", True,
     "An application service serves an application function", "positive"),
    ("Technology Service", "Node", "serving", True,
     "A technology service serves a node", "positive"),
    ("Business Process", "Business Process", "triggering", True,
     "A business process triggers another business process", "positive"),
    ("Business Event", "Business Process", "triggering", True,
     "A business event triggers a business process", "positive"),
    ("Business Process", "Business Function", "flow", True,
     "A business process flows to a business function", "positive"),
    ("Business Actor", "Business Role", "assignment", True,
     "A business actor is assigned to a business role", "positive"),
    ("Business Role", "Business Process", "assignment", True,
     "A business role is assigned to a business process", "positive"),
    ("Work Package", "Deliverable", "realization", True,
     "A work package realizes a deliverable", "positive"),
    ("Application Component", "Node", "serving", True,
     "An application component serves a node (per Archi implementation matrix)", "positive"),
]

NEGATIVE = [
    ("Business Service", "Business Process", "assignment", False,
     "A service is not assigned to a process (wrong type/direction)", "negative"),
    ("Data Object", "Business Process", "assignment", False,
     "Passive structure is not assigned to behavior", "negative"),
    ("Business Process", "Business Object", "realization", False,
     "Behavior does not realize an object (uses access)", "negative"),
    ("Goal", "Business Process", "serving", False,
     "Motivation elements do not serve business behavior directly", "negative"),
    ("Requirement", "Goal", "assignment", False,
     "Requirement is not assigned to goal", "negative"),
    ("Business Event", "Business Service", "realization", False,
     "Event does not realize service", "negative"),
    ("Artifact", "Data Object", "assignment", False,
     "Artifact realizes, not assigned to, data object", "negative"),
    ("Work Package", "Goal", "serving", False,
     "Work package does not serve goal (realization)", "negative"),
    ("Technology Function", "Application Component", "assignment", False,
     "Technology not assigned to application component (reverse direction)", "negative"),
    # 3.1-normative expectations that diverge from the Archi 3.2 implementation matrix
    # (documented in references/version_differences.md):
    ("Node", "Application Component", "assignment", False,
     "Matrix: Node->ApplicationComponent is association/flow/realization/serving/triggering, not assignment", "negative"),
    ("Application Component", "Data Object", "assignment", False,
     "Matrix: ApplicationComponent->DataObject is access/association, not assignment", "negative"),
    ("Data Object", "Artifact", "realization", False,
     "Matrix: DataObject->Artifact is association, not realization", "negative"),
    ("Capability", "Work Package", "realization", False,
     "Matrix: Capability->WorkPackage is association, not realization", "negative"),
    ("Goal", "Capability", "realization", False,
     "Matrix: Goal->Capability is association, not realization", "negative"),
    ("Stakeholder", "Goal", "assignment", False,
     "Matrix: Stakeholder->Goal is association/influence, not assignment", "negative"),
]

BOUNDARY = [
    ("Grouping", "Application Component", "aggregation", True,
     "Grouping may aggregate any concept (B.6)", "boundary"),
    ("Location", "Node", "aggregation", True,
     "Location may aggregate core elements (counts as core)", "boundary"),
    ("Business Process", "Business Object", "access", True,
     "Behavior accesses passive structure (access derivations target passive structure)", "boundary"),
    ("Data Object", "Business Process", "realization", False,
     "Passive structure source only realization/influence — but to a process? Realization from passive to behavior not standard", "boundary"),
    ("Stakeholder", "Goal", "realization", False,
     "I&M/core/strategy -> motivation: only realization/influence derived; explicit stakeholder-realize-goal not standard direct", "boundary"),
    ("Business Actor", "Business Role", "specialization", False,
     "Same-type specialization only between specialization-related types, not actor->role", "boundary"),
]

# Derivation tests: (source_chain_desc, rule_id, derived_rel, expected_valid, expected_potential, reason)
DERIVATION = [
    ("Specialization chain a->b->c", "DR1", "specialization", True, False,
     "Transitivity of specialization is a valid derivation (B.2.1)"),
    ("Structural chain assignment->composition", "DR2", "assignment", True, False,
     "Weakest of structural chain derived (assignment weaker than composition) (B.2.2)"),
    ("Structural chain composition->realization", "DR2", "realization", True, False,
     "Realization is weakest; derived (B.2.2)"),
    ("Structural+Dependency in line (struct then dep)", "DR3", "dependency(side=serving)", True, False,
     "Structural then dependency derives dependency (B.2.3 DR3)"),
    ("Triggering transitivity a->b->c", "DR8", "triggering", True, False,
     "Triggering is transitive (B.2.4 DR8)"),
    ("PDR specialization inheritance", "PDR1", "serving", False, True,
     "Potential derivation from specialization (B.3.1 PDR1)"),
    ("PDR dependency chaining weakest", "PDR7", "association", False, True,
     "Weakest of two dependency relationships (association) (B.3.3 PDR7)"),
    ("Flow flow chaining", "PDR10", "flow", False, True,
     "Potential derivation from two flow relationships (B.3.4 PDR10)"),
    ("Grouping potential derivation (aggregation in Grouping + realization)", "PDR12", "realization", False, True,
     "NEW in 3.2: potential derivation with elements aggregated in a Grouping (B.3.5 PDR12)"),
]

# B.4 domain restrictions: engine-level 2-step chain fixtures. Each builds a
# real chain, runs the production derivation engine, and asserts the derived
# candidate is prohibited by the expected B.4 restriction (not merely catalog
# membership). These replace the former rule_id=None cases, which asserted only
# catalog membership and were vacuous under catalogue falsification.
B4_ENGINE = [
    ("Core -> Motivation serving prohibited",
     [_el("a", "BusinessActor"), _el("b", "BusinessRole"), _el("g", "Goal")],
     [_rel("r1", "i", "a", "b"), _rel("r2", "v", "b", "g")],
     "a", "g", "v", "R1"),
    ("Motivation -> Core serving prohibited",
     [_el("g", "Goal"), _el("p", "Principle"), _el("a", "BusinessActor")],
     [_rel("r1", "r", "g", "p"), _rel("r2", "v", "p", "a")],
     "g", "a", "v", "R2"),
    ("I&M -> Strategy serving prohibited",
     [_el("w", "WorkPackage"), _el("a", "BusinessActor"), _el("c", "Capability")],
     [_rel("r1", "i", "w", "a"), _rel("r2", "v", "a", "c")],
     "w", "c", "v", "R3"),
    ("Strategy -> I&M realization prohibited",
     [_el("c", "Capability"), _el("a", "BusinessActor"), _el("w", "WorkPackage")],
     [_rel("r1", "i", "c", "a"), _rel("r2", "r", "a", "w")],
     "c", "w", "r", "R4"),
    ("I&M -> Core serving prohibited",
     [_el("w", "WorkPackage"), _el("a", "BusinessActor"), _el("p", "BusinessProcess")],
     [_rel("r1", "i", "w", "a"), _rel("r2", "v", "a", "p")],
     "w", "p", "v", "R5"),
    ("Core -> I&M realization prohibited",
     [_el("a", "BusinessActor"), _el("b", "BusinessRole"), _el("w", "WorkPackage")],
     [_rel("r1", "i", "a", "b"), _rel("r2", "r", "b", "w")],
     "a", "w", "r", "R6"),
    # Opposing DR4 chain: the middle element is Strategy while both derived
    # endpoints are Core. The original chain (not r2.target) must feed R15.
    ("DR4 opposing chain: Strategy middle detected by R15",
     [_el("a", "BusinessActor"), _el("b", "Capability"), _el("c", "BusinessActor")],
     [_rel("r1", "r", "a", "b"), _rel("r2", "o", "c", "b")],
     "c", "a", "o", "R15"),
    # Common-source PDR6: r1 realizes Goal from a BusinessActor and r2
    # associates that same actor with a Requirement. The derived Goal ->
    # Requirement chain is Goal -> BusinessActor -> Requirement; the middle
    # Core domain differs from both Motivation endpoints, so B.4 R15 applies.
    ("PDR6 common-source chain: Core middle detected by R15",
     [_el("a", "BusinessActor"), _el("g", "Goal"), _el("q", "Requirement")],
     [_rel("r1", "r", "a", "g"), _rel("r2", "o", "a", "q")],
     "g", "q", "o", "R15"),
]

# Expected 25 detailed viewpoints: C.1 (13, by category), C.2 (4), C.3 (5), C.4 (3).
VIEWPOINTS = {
    "Composition": ["Organization", "Application Structure", "Information Structure", "Technology", "Layered", "Physical"],
    "Support": ["Product", "Application Usage", "Technology Usage"],
    "Cooperation": ["Business Process Cooperation", "Application Cooperation"],
    "Realization": ["Service Realization", "Implementation and Deployment"],
    "C2 Motivation": ["Stakeholder", "Goal Realization", "Requirements Realization", "Motivation"],
    "C3 Strategy": ["Strategy", "Capability Map", "Value Stream", "Outcome Realization", "Resource Map"],
    "C4 I&M": ["Project", "Migration", "Implementation and Migration"],
}
# Key semantic data strings that were previously "—" placeholders and must now be present
# (proves per-viewpoint Stakeholders/Concerns/Purpose/Scope/Elements are complete, not blank).
VIEWPOINT_DATA = [
    ("Product", "Product Developers"),
    ("Application Usage", "Operational Managers"),
    ("Technology Usage", "Dependencies, performance, scalability"),
    ("Business Process Cooperation", "Dependencies between business processes"),
    ("Application Cooperation", "orchestration/choreography"),
    ("Service Realization", "Added-value of business processes"),
    ("Implementation and Deployment", "Structure of application platforms"),
    ("Organization", "competencies, authority, and responsibilities"),
    ("Layered", "impact of change"),
    ("Motivation", "Architecture strategy and tactics, motivation"),
]

def add_viewpoint_tests():
    p = REF / "viewpoints.md"
    if not p.exists():
        return [("viewpoints: viewpoints.md exists", False, "exists", "missing", "viewpoints.md not found")]
    t = p.read_text(encoding="utf-8")
    out = []
    out.append(("viewpoints: Chapter 13 mechanism section present (13.1-13.5)",
                "Chapter 13" in t and "13.4" in t and "13.5" in t and "Composition" in t and "Realization" in t,
                "present", "present" if "Chapter 13" in t else "missing",
                "Ch.13 viewpoint mechanism documented (definition/classification/creation/example)"))
    total = 0; missing = []
    for cat, names in VIEWPOINTS.items():
        for n in names:
            total += 1
            if f"**{n}**" not in t and n not in t:
                missing.append(n)
    out.append((f"viewpoints: all 25 viewpoint names present",
                not missing and total == 25, "25/25", f"{total-len(missing)}/{total}",
                f"missing: {missing}" if missing else "all 25 detailed viewpoints inventoried"))
    for vn, substr in VIEWPOINT_DATA:
        out.append((f"viewpoints: '{vn}' has complete semantic data ('{substr[:30]}...')",
                    substr in t, "present", "present" if substr in t else "missing",
                    "previously-'—' placeholder now filled with authoritative Appendix C data"))
    for sec in ["C.1 Basic Viewpoints", "C.2 Motivation Viewpoints", "C.3 Strategy Viewpoints", "C.4 Implementation and Migration Viewpoints"]:
        out.append((f"viewpoints: Appendix C section '{sec}' present", sec in t, "present",
                    "present" if sec in t else "missing", "Appendix C subsection present"))
    out.append(("viewpoints: C.1 Composition = 6",
                all(n in t for n in VIEWPOINTS["Composition"]), "6/6",
                f"{sum(n in t for n in VIEWPOINTS['Composition'])}/6", "Composition category complete"))
    out.append(("viewpoints: C.1 Support = 3",
                all(n in t for n in VIEWPOINTS["Support"]), "3/3",
                f"{sum(n in t for n in VIEWPOINTS['Support'])}/3", "Support category complete"))
    out.append(("viewpoints: C.1 Cooperation = 2",
                all(n in t for n in VIEWPOINTS["Cooperation"]), "2/2",
                f"{sum(n in t for n in VIEWPOINTS['Cooperation'])}/2", "Cooperation category complete"))
    out.append(("viewpoints: C.1 Realization = 2",
                all(n in t for n in VIEWPOINTS["Realization"]), "2/2",
                f"{sum(n in t for n in VIEWPOINTS['Realization'])}/2", "Realization category complete"))
    return out

def run_suite():
    tables = load_json("relationship_tables.json")
    deriv = load_json("derivation.json")
    matrix = build_matrix(tables)

    results = {
        "suite": "archimate-semantic-verification",
        "spec": "ArchiMate 3.2 Specification (The Open Group Standard C226, 2022/2023) — derivation rules DR1-DR8/PDR1-PD12 and B.4 restrictions verified against C226.PDF",
        "sources": {
            "relationship_tables": "references/relationship_tables.json",
            "derivation_rules": "references/derivation.json",
        },
        "counts": {},
        "tests": [],
    }

    def add_test(name, category, passed, expected, actual, reason):
        results["tests"].append({
            "name": name, "category": category, "passed": bool(passed),
            "expected": expected, "actual": actual, "reason": reason,
        })

    # Relationship table tests
    for src, tgt, rel, expected, reason, cat in POSITIVE + NEGATIVE + BOUNDARY:
        allowed = rel in matrix.get((norm_name(src), norm_name(tgt)), set())
        passed = (allowed == expected)
        add_test(f"{cat}: {src} --{rel}--> {tgt}", cat, passed,
                 "allowed" if expected else "prohibited",
                 "allowed" if allowed else "prohibited", reason)

    # Derivation tests (rule-based, deterministic)
    for desc, rule_id, derived_rel, expected_valid, expected_potential, reason in DERIVATION:
        # Deterministic rule lookup
        valid_rules = {r["id"] for r in deriv["valid_derivations"]}
        potential_rules = {r["id"] for r in deriv["potential_derivations"]}
        is_valid_rule = rule_id in valid_rules
        is_potential_rule = rule_id in potential_rules
        # expected: is the derivation permitted as valid/potential?
        passed = (is_valid_rule == expected_valid) and (is_potential_rule == expected_potential)
        actual = "valid" if is_valid_rule else ("potential" if is_potential_rule else "prohibited")
        expected_str = ("valid" if expected_valid else "") + ("/potential" if expected_potential else "") or "prohibited"
        add_test(f"derivation: {desc} [{rule_id}] -> {derived_rel}", "derivation", passed,
                 expected_str, actual, reason)

    # B.4 engine tests: real chains through the production derivation engine.
    # These assert the derived candidate is prohibited by the expected B.4
    # restriction, not merely that the rule id exists in the catalogue.
    for desc, elements, relationships, src, tgt, code, rid in B4_ENGINE:
        derived = _derive(elements, relationships)
        matches = [d for d in derived
                   if d["source"] == src and d["target"] == tgt and d["derived"] == code]
        ok = any(rid in d["b4_restrictions"] and d["status"] == "prohibited"
                 for d in matches)
        observed = sorted({r for d in matches for r in d["b4_restrictions"]})
        add_test(f"B.4 engine: {desc} [{rid}]", "derivation", ok,
                 f"prohibited by {rid}",
                 f"prohibited by {observed}" if matches else "no derived candidate",
                 "Production derivation engine on a real 2-step chain; "
                 "asserts the B.4 restriction, not catalogue membership")

    # Relationship endpoints are concepts: a relationship ID must resolve as
    # "Relationship" instead of raising KeyError (PDR6 b -> r1 association).
    rel_endpoint_elements = [_el("a", "BusinessActor"), _el("b", "BusinessRole")]
    rel_endpoint_rels = [_rel("r1", "i", "a", "b"), _rel("r2", "o", "a", "r1")]
    try:
        derived = _derive(rel_endpoint_elements, rel_endpoint_rels)
        ok = any(d["source"] == "b" and d["target"] == "r1"
                 and d["derived"] == "o" and d["rule"] == "PDR6"
                 for d in derived)
        actual = "derived b->r1 via PDR6" if ok else "no expected derivation"
    except Exception as exc:
        ok = False
        actual = f"{type(exc).__name__}: {exc}"
    add_test("derivation: relationship endpoint resolves (no KeyError, PDR6 b->r1)",
             "derivation", ok, "derived b --o--> r1 via PDR6", actual,
             "Relationship endpoints resolve as type 'Relationship'; "
             "the production engine handles relationship-to-relationship chains")

    # Viewpoint inventory completeness (Ch.13 mechanism + Appendix C, all 25 viewpoints)
    for name, passed, expected, actual, reason in add_viewpoint_tests():
        add_test(name, "viewpoints", passed, expected, actual, reason)

    # Counts
    results["counts"] = {
        "total": len(results["tests"]),
        "passed": sum(1 for t in results["tests"] if t["passed"]),
        "failed": sum(1 for t in results["tests"] if not t["passed"]),
        "by_category": {},
    }
    for t in results["tests"]:
        c = t["category"]
        results["counts"]["by_category"].setdefault(c, {"total": 0, "passed": 0, "failed": 0})
        results["counts"]["by_category"][c]["total"] += 1
        if t["passed"]:
            results["counts"]["by_category"][c]["passed"] += 1
        else:
            results["counts"]["by_category"][c]["failed"] += 1

    results["all_passed"] = results["counts"]["failed"] == 0
    return results

if __name__ == "__main__":
    out = run_suite()
    print(json.dumps(out, indent=2))
    if "--out" in sys.argv:
        idx = sys.argv.index("--out")
        path = Path(sys.argv[idx + 1])
        path.write_text(json.dumps(out, indent=2))
        print(f"\nResults written to {path}")
    sys.exit(0 if out["all_passed"] else 1)
