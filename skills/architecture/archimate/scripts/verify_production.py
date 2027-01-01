#!/usr/bin/env python3
"""
verify_production.py — production-level semantic validation and architectural
coherence regression for the `archimate` skill.

Exercises the real production implementation (scripts/validate_model.py) on
generated .archimate models and the explicitly supplied approved AI News
Bulletin Motivation manifest. Manifest-specific assertions are derived from the
current approved manifest; reusable ACRP patterns are exercised on separate,
disposable synthetic models so they do not depend on historical element IDs or
counts. See references/architectural-coherence.md for the classifications.

  TC-A  isolated valid goal              -> quality warning, NOT a violation
  TC-B  permitted but semantically mismatched Constraint->Goal Realization
        -> B.5-permitted; semantic review is separate from normative validation
  TC-C  Requirement->Driver serving      -> absent from B.5; representation
        limitation, NOT a violation
  TC-D  Principle->Outcome Realization   -> B.5-permitted; semantic review is
        separate from normative validation
  TC-Cx Constraint->Goal Realization      -> valid counterexample
  TC-R1 Stakeholder<->Driver Association -> valid counterexamples
  TC-R2 Meaning<->Principle/Stakeholder Association -> valid counterexamples
  TC-R3 Outcome->Outcome Influence       -> valid counterexamples
  TC-R4 Value<->Stakeholder Association  -> valid counterexamples

The manifest is only read; its source model and checksum must not change. The
script writes disposable .archimate files to a temporary directory.

Exit 0 iff all production checks and coherence expectations hold; else 1.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

HERE = os.path.dirname(os.path.abspath(__file__))
VALIDATOR = os.path.join(HERE, "validate_model.py")
# The approved manifest is machine-local/possibly sensitive; it is never
# hardcoded. verify.sh exposes it explicitly via --manifest or
# ARCHIMATE_MANIFEST. Without one, the synthetic checks still run and the
# 15 fixture/coherence checks are reported as SKIPPED (not passed).

XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
NS = 'xmlns:archimate="http://www.archimatetool.com/archimate"'


def build_model(name, elements, rels, dup=False):
    """Build a disposable .archimate model (same fixture builder as the demo).

    Element tuples may include a fourth documentation value; relationship
    tuples may include a fifth rationale/documentation value.
    """
    def documentation_xml(text):
        return f"<documentation>{escape(text)}</documentation>" if text else ""

    element_xml = []
    for item in elements:
        typ, element_name, ident = item[:3]
        documentation = item[3] if len(item) > 3 else ""
        element_xml.append(
            f'    <element xsi:type="archimate:{typ}" name="{element_name}" '
            f'id="{ident}">{documentation_xml(documentation)}</element>\n')
    e = "".join(element_xml)

    relationship_xml = []
    for item in rels:
        typ, relationship_name, source, target = item[:4]
        rationale = item[4] if len(item) > 4 else ""
        relationship_xml.append(
            f'    <element xsi:type="archimate:{typ}" name="{relationship_name}" '
            f'id="id-r-{relationship_name}" source="{source}" target="{target}">'
            f'{documentation_xml(rationale)}</element>\n')
    r = "".join(relationship_xml)
    if dup:
        e += ('    <element xsi:type="archimate:BusinessActor" name="Customer" '
              'id="id-e-customer2"></element>\n')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<archimate:model {XSI} {NS} name="SemVal {name}" id="id-m" version="5.0.0">\n'
            '  <folder name="Business" id="id-fb" type="business"/>\n'
            '  <folder name="Motivation" id="id-fm" type="motivation"/>\n'
            '  <folder name="Technology" id="id-ft" type="technology"/>\n'
            '  <folder name="Relations" id="id-fr" type="relations"/>\n'
            + e + r + '</archimate:model>\n')


def write_manifest_model(manifest, path):
    """Deterministically render the approved manifest as a disposable .archimate.

    The manifest is the canonical fixture; this is a read-only test projection
    (no fixture writes). XML-special characters are escaped correctly.
    """
    def esc(t):
        return escape(str(t), {'"': "&quot;"})

    els = "".join(
        '  <element xsi:type="archimate:%s" name=%s id="%s">'
        '<documentation>%s</documentation></element>\n'
        % (esc(e["type"]), quoteattr(e["name"]), esc(e["id"]),
           esc(e.get("documentation", "")))
        for e in manifest["elements"])
    rels = "".join(
        '  <element xsi:type="archimate:%sRelationship" name=%s '
        'id="id-r-%s" source="%s" target="%s">'
        '<documentation>%s</documentation></element>\n'
        % (esc(r["type"]), quoteattr(r["id"]), esc(r["id"]),
           esc(r["source"]), esc(r["target"]), esc(r.get("rationale", "")))
        for r in manifest["relationships"])
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<archimate:model {XSI} {NS} name={quoteattr(manifest["name"])} '
           'id="id-m" version="5.0.0">\n'
           '  <folder name="Motivation" id="id-fm" type="motivation"/>\n'
           + els + rels + '</archimate:model>\n')
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(xml)


def run_validator(model, *extra):
    p = subprocess.run([sys.executable, VALIDATOR, model, *extra],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def validate_json(model, *extra):
    rc, out = run_validator(model, "--json", *extra)
    try:
        return rc, json.loads(out)
    except json.JSONDecodeError:
        return rc, {"_raw": out}


def assert_condition(cond, msg, detail=""):
    print(("  [PASS] " if cond else "  [FAIL] ") + msg)
    if not cond and detail:
        print("         " + str(detail).replace("\n", "\n         "))
    return 0 if cond else 1


def find_derived(j, src, tgt, code, rule=None):
    for d in j.get("derived_relationships", []):
        if (d.get("source") == src and d.get("target") == tgt
                and d.get("derived") == code
                and (rule is None or d.get("rule") == rule)):
            return d
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=None,
                    help="path to the AI News Bulletin approved manifest JSON "
                         "(default: $ARCHIMATE_MANIFEST; omit to skip fixture checks)")
    ap.add_argument("--no-fixture", action="store_true",
                    help="skip the manifest fixture tests")
    ap.add_argument("--require-manifest", action="store_true",
                    help="fail if no manifest is configured (CI mode)")
    args = ap.parse_args()

    # An explicitly supplied (CLI or env) manifest that is missing is an
    # error; only omitting both sources legitimately skips the fixture checks.
    manifest_explicit = (
        any(a == "--manifest" or a.startswith("--manifest=") for a in sys.argv[1:])
        or bool(os.environ.get("ARCHIMATE_MANIFEST"))
    )
    if args.manifest is None:
        args.manifest = os.environ.get("ARCHIMATE_MANIFEST")

    if not args.no_fixture:
        if args.manifest and os.path.isfile(args.manifest):
            pass
        elif args.require_manifest or manifest_explicit:
            print(f"  [FAIL] fixture manifest not found or not configured: "
                  f"{args.manifest or '(none)'}")
            print("== PRODUCTION/COHERENCE REGRESSION: FAIL ==")
            return 1
        else:
            print(f"  [SKIP] fixture manifest not found: "
                  f"{args.manifest or '(none configured)'}")
            print("  [SKIP] 15 fixture/coherence checks skipped; set "
                  "ARCHIMATE_MANIFEST or pass --manifest to run them.")
            # Run the synthetic checks (sections 1-5) in a child process so
            # the fixture block is skipped explicitly rather than silently.
            proc = subprocess.run(
                [sys.executable, os.path.abspath(__file__), "--no-fixture"],
                capture_output=True, text=True)
            print(proc.stdout, end="")
            if proc.stderr:
                print(proc.stderr, end="")
            return proc.returncode

    fails = 0
    checks = 0

    def ck(cond, msg, detail=""):
        nonlocal fails, checks
        checks += 1
        fails += assert_condition(cond, msg, detail)

    with tempfile.TemporaryDirectory(prefix="archimate-production-") as work:
        # ---- 1. Production validator: valid model PASS ----
        valid = os.path.join(work, "valid.archimate")
        open(valid, "w").write(build_model(
            "valid",
            [("BusinessActor", "Customer", "id-e-cust"),
             ("BusinessObject", "Order", "id-e-order"),
             ("Goal", "Grow Revenue", "id-e-goal"),
             ("Node", "Server", "id-e-srv")],
            [("InfluenceRelationship", "Customer influences Grow Revenue",
              "id-e-cust", "id-e-goal"),
             ("AccessRelationship", "Customer accesses Order",
              "id-e-cust", "id-e-order")]))
        rc, j = validate_json(valid)
        ck(rc == 0 and j.get("status") == "PASS",
           "production: valid model -> PASS (exit 0)", j.get("_raw", "")[:400])

        # ---- 2. Production validator: prohibited relationship + duplicate ----
        invalid = os.path.join(work, "invalid.archimate")
        open(invalid, "w").write(build_model(
            "invalid",
            [("BusinessActor", "Customer", "id-e-cust"),
             ("BusinessObject", "Order", "id-e-order"),
             ("Goal", "Grow Revenue", "id-e-goal"),
             ("Node", "Server", "id-e-srv")],
            [("InfluenceRelationship", "Customer influences Grow Revenue",
              "id-e-cust", "id-e-goal"),
             ("AccessRelationship", "Customer accesses Order",
              "id-e-cust", "id-e-order"),
             ("AssignmentRelationship", "Revenue goal assigned to Server",
              "id-e-goal", "id-e-srv")],
            dup=True))
        rc, j = validate_json(invalid)
        prohibited = j.get("direct_prohibited", [])
        ck(rc == 1 and j.get("status") == "FAIL",
           "production: invalid model -> FAIL (exit 1)", j.get("_raw", "")[:400])
        ck(any(p.get("source") == "Goal" and p.get("target") == "Node"
               and p.get("rel") == "i" and p.get("allowed") == ["o"]
               for p in prohibited),
           "production: prohibited Goal --i--> Node is flagged with allowed=['o']",
           prohibited)
        ck(len(j.get("possible_duplicate_identities", [])) == 1,
           "production: duplicate canonical identity is flagged",
           j.get("possible_duplicate_identities"))

        # ---- 3. Impact closure regression (downstream must not be empty) ----
        rc, j = validate_json(valid, "--impact", "Customer")
        downstream = j.get("impact", {}).get("downstream", [])
        ck("BusinessObject" in downstream and "Goal" in downstream,
           "production: impact closure reaches BusinessObject and Goal (not empty)",
           downstream)

        # ---- 4. DR2 two-step structural chain ----
        chain = os.path.join(work, "chain.archimate")
        open(chain, "w").write(build_model(
            "chain",
            [("BusinessActor", "A", "a"), ("BusinessRole", "B", "b"),
             ("BusinessProcess", "C", "c")],
            [("AssignmentRelationship", "A assigned to B", "a", "b"),
             ("AssignmentRelationship", "B assigned to C", "b", "c")]))
        rc, j = validate_json(chain)
        d = find_derived(j, "a", "c", "i", "DR2")
        ck(d is not None and d.get("status") == "valid",
           "production: DR2 derives a --i--> c from a->b->c (both orderings)",
           d)

        # ---- 5. PDR12 grouping fan-out ----
        grp = os.path.join(work, "pdr12.archimate")
        open(grp, "w").write(build_model(
            "pdr12",
            [("Grouping", "grp", "grp"),
             ("ApplicationComponent", "ac", "ac"),
             ("ApplicationService", "as", "as")],
            [("CompositionRelationship", "grp composes ac", "grp", "ac"),
             ("RealizationRelationship", "grp realizes as", "grp", "as")]))
        rc, j = validate_json(grp)
        d = find_derived(j, "ac", "as", "r", "PDR12")
        ck(d is not None and d.get("status") == "potential",
           "production: PDR12 derives ac --r--> as from grouping fan-out",
           d)

        if args.no_fixture:
            print("\n  [INFO] fixture tests skipped (--no-fixture)")
        else:
            if not os.path.isfile(args.manifest):
                print(f"  [FAIL] fixture manifest not found: {args.manifest}")
                print("== PRODUCTION/COHERENCE REGRESSION: FAIL ==")
                return 1
            with open(args.manifest, encoding="utf-8") as fh:
                manifest = json.load(fh)

            # ---- 6. Fixture converts and is B.5-clean ----
            fx = os.path.join(work, "news-bulletin.archimate")
            write_manifest_model(manifest, fx)
            rc, raw = run_validator(fx, "--connectivity", "--json")
            j = json.loads(raw)
            ck(rc == 0 and j.get("status") == "PASS",
               "fixture: converted manifest validates (PASS, exit 0)",
               raw[:400])
            ck(j.get("elements") == len(manifest["elements"])
               and j.get("relationships") == len(manifest["relationships"]),
               "fixture: approved manifest element/relationship counts preserved",
               f"actual={j.get('elements')}/{j.get('relationships')} "
               f"expected={len(manifest['elements'])}/{len(manifest['relationships'])}")
            ck(j.get("direct_prohibited") == []
               and j.get("not_in_matrix_or_dangling") == []
               and j.get("possible_duplicate_identities") == [],
               "fixture: 0 prohibited / 0 not-in-matrix / 0 duplicate identities",
               {"prohibited": j.get("direct_prohibited"),
                "not_in_matrix": j.get("not_in_matrix_or_dangling"),
                "duplicates": j.get("possible_duplicate_identities")})

            # ---- 7. TC-A: isolated goal -> warning, not violation ----
            isolated = os.path.join(work, "tc-a-isolated-goal.archimate")
            open(isolated, "w").write(build_model(
                "tc-a-isolated-goal",
                [("Goal", "Isolated valid goal", "tc-a-goal")], []))
            rc_a, a = validate_json(isolated, "--connectivity")
            conn_txt = a.get("connectivity", {}).get("warnings", [])
            ck(rc_a == 0 and a.get("status") == "PASS",
               "TC-A: isolated valid goal remains normatively valid",
               a.get("_raw", "")[:400])
            ck(any("isolated element" in w and "Isolated valid goal" in w
                   for w in conn_txt),
               "TC-A: connectivity reports the isolated goal as a warning",
               conn_txt)
            ck(a.get("direct_prohibited") == [],
               "TC-A: isolation is NOT reported as a normative violation",
               a.get("direct_prohibited"))

            # ---- 8. TC-B: permitted but semantically mismatched relationship ----
            tc_b = os.path.join(work, "tc-b-semantic-mismatch.archimate")
            open(tc_b, "w").write(build_model(
                "tc-b-semantic-mismatch",
                [("Constraint", "Audio consumable while walking", "tc-b-constraint"),
                 ("Goal", "Serve visual learners through a reading edition", "tc-b-goal")],
                [("RealizationRelationship", "Constraint realizes Goal",
                  "tc-b-constraint", "tc-b-goal")]))
            rc_b, b = validate_json(tc_b)
            ck(rc_b == 0 and b.get("status") == "PASS",
               "TC-B: permitted-but-mismatched example passes normative validation",
               b.get("_raw", "")[:400])
            ck(b.get("direct_prohibited") == [],
               "TC-B: semantic mismatch is not mislabeled as a B.5 violation",
               b.get("direct_prohibited"))
            print("  [FINDING] TC-B architectural defect (interpretation, not a "
                  "normative violation): Constraint->Goal Realization is "
                  "B.5-permitted, so normative validation cannot determine "
                  "whether its meaning matches stakeholder intent; semantic "
                  "review remains required.")

            # ---- 9. TC-C: R3->P4 is a graph edge; R3->D3 is text-only ----
            matrix_path = os.path.join(HERE, "..", "references",
                                      "relationship_tables.json")
            matrix = json.load(open(matrix_path, encoding="utf-8"))["allowed_relationships"]
            allowed_rd = None
            for e in matrix:
                if e["source"] == "Requirement" and e["target"] == "Driver":
                    allowed_rd = set(e["relationships"])

            tc_c = os.path.join(work, "tc-c-traceability.archimate")
            tc_c_model = build_model(
                "tc-c-traceability",
                [("Requirement", "Requirement R3", "tc-c-r3",
                  "Traceability claim: realizes Principle P4; serves Driver D3."),
                 ("Principle", "Principle P4", "tc-c-p4"),
                 ("Driver", "Driver D3", "tc-c-d3")],
                [("RealizationRelationship", "R3 realizes P4",
                  "tc-c-r3", "tc-c-p4")])
            with open(tc_c, "w", encoding="utf-8") as fh:
                fh.write(tc_c_model)
            tc_c_root = ET.fromstring(tc_c_model)
            tc_c_elements = tc_c_root.findall("element")
            r3 = next((e for e in tc_c_elements if e.get("id") == "tc-c-r3"), None)
            r3_documentation = r3.findtext("documentation", "") if r3 is not None else ""
            tc_c_edges = [
                (e.get("source"), e.get("target"),
                 e.get("{http://www.w3.org/2001/XMLSchema-instance}type", ""))
                for e in tc_c_elements if e.get("source") and e.get("target")]
            tc_c_pattern = (
                "realizes Principle P4" in r3_documentation
                and "serves Driver D3" in r3_documentation
                and ("tc-c-r3", "tc-c-p4", "archimate:RealizationRelationship")
                    in tc_c_edges
                and not any(source == "tc-c-r3" and target == "tc-c-d3"
                            for source, target, _ in tc_c_edges))
            ck(tc_c_pattern,
               "TC-C: R3->P4 is graphified while the claimed R3->D3 traceability is text-only",
               {"documentation": r3_documentation, "edges": tc_c_edges})
            ck(allowed_rd == {"association", "influence"},
               "TC-C: Requirement->Driver permits only Association/Influence",
               allowed_rd)
            rc_c, c = validate_json(tc_c)
            ck(rc_c == 0 and c.get("status") == "PASS"
               and c.get("direct_prohibited") == [],
               "TC-C: production validator accepts the traceability gap as non-normative",
               {"exit": rc_c, "status": c.get("status"),
                "prohibited": c.get("direct_prohibited")})
            print("  [FINDING] TC-C improvement opportunity / representation "
                  "limitation (not a violation): the model documents R3->D3 "
                  "traceability but has no graph edge; B.5 permits only "
                  "Association and Influence, not Serving, for Requirement->Driver.")

            # ---- 10. TC-D: Principle->Outcome Realization is permitted -----
            tc_d = os.path.join(work, "tc-d-principle-outcome.archimate")
            tc_d_model = build_model(
                "tc-d-principle-outcome",
                [("Principle", "Principle P", "tc-d-principle"),
                 ("Outcome", "Outcome O", "tc-d-outcome")],
                [("RealizationRelationship", "Principle realizes Outcome",
                  "tc-d-principle", "tc-d-outcome",
                  "Rationale: Principle P underpins Outcome O.")])
            with open(tc_d, "w", encoding="utf-8") as fh:
                fh.write(tc_d_model)
            tc_d_root = ET.fromstring(tc_d_model)
            tc_d_relationship = next(
                (e for e in tc_d_root.findall("element")
                 if e.get("source") == "tc-d-principle"
                 and e.get("target") == "tc-d-outcome"), None)
            tc_d_rationale = (tc_d_relationship.findtext("documentation", "")
                              if tc_d_relationship is not None else "")
            rationale_has_trigger = (
                "underpins" in tc_d_rationale
                and tc_d_relationship is not None
                and tc_d_relationship.get(
                    "{http://www.w3.org/2001/XMLSchema-instance}type", ""
                ).endswith("RealizationRelationship"))
            rc_d, d = validate_json(tc_d)
            matrix_path = os.path.join(HERE, "..", "references",
                                      "relationship_tables.json")
            matrix = json.load(open(matrix_path, encoding="utf-8"))["allowed_relationships"]
            allowed_po = None
            for e in matrix:
                if e["source"] == "Principle" and e["target"] == "Outcome":
                    allowed_po = set(e["relationships"])
            ck(allowed_po is not None and "realization" in allowed_po
               and rationale_has_trigger,
               "TC-D: permitted Principle->Outcome Realization has the stated 'underpins' rationale",
               {"allowed": allowed_po, "rationale": tc_d_rationale})
            ck(rc_d == 0 and d.get("status") == "PASS",
               "TC-D: permitted Principle->Outcome Realization passes production validation",
               d.get("_raw", "")[:400])
            ck(d.get("direct_prohibited") == [],
               "TC-D: potential semantic mismatch is NOT a normative violation",
               d.get("direct_prohibited"))
            if rationale_has_trigger:
                print("  [FINDING] TC-D quality warning / possible architectural "
                      "defect pending intent confirmation (not a normative "
                      "violation): the recorded rationale says the principle "
                      "'underpins' the outcome, while the relationship is "
                      "Realization; confirm intent instead of inferring it from B.5.")


            # ---- 11. Valid counterexamples accepted (TC-Cx, TC-R1..R4) ----
            counterexample = os.path.join(work, "valid-counterexamples.archimate")
            open(counterexample, "w").write(build_model(
                "valid-counterexamples",
                [("Constraint", "Constraint C1", "tc-cx-constraint"),
                 ("Goal", "Goal G1", "tc-cx-goal"),
                 ("Stakeholder", "Stakeholder S1", "tc-r1-s1"),
                 ("Stakeholder", "Stakeholder S2", "tc-r1-s2"),
                 ("Driver", "Driver D1", "tc-r1-d1"),
                 ("Driver", "Driver D2", "tc-r1-d2"),
                 ("Driver", "Driver D3", "tc-r1-d3"),
                 ("Meaning", "Meaning M1", "tc-r2-meaning"),
                 ("Principle", "Principle P3", "tc-r2-principle"),
                 ("Outcome", "Outcome O1", "tc-r3-o1"),
                 ("Outcome", "Outcome O2", "tc-r3-o2"),
                 ("Outcome", "Outcome O3", "tc-r3-o3"),
                 ("Value", "Value V1", "tc-r4-value")],
                [("RealizationRelationship", "C1 realizes G1",
                  "tc-cx-constraint", "tc-cx-goal"),
                 ("AssociationRelationship", "S1 concerns D1", "tc-r1-s1", "tc-r1-d1"),
                 ("AssociationRelationship", "S1 concerns D2", "tc-r1-s1", "tc-r1-d2"),
                 ("AssociationRelationship", "S1 concerns D3", "tc-r1-s1", "tc-r1-d3"),
                 ("AssociationRelationship", "S2 concerns D1", "tc-r1-s2", "tc-r1-d1"),
                 ("AssociationRelationship", "M1 associates P3", "tc-r2-meaning", "tc-r2-principle"),
                 ("AssociationRelationship", "M1 associates S1", "tc-r2-meaning", "tc-r1-s1"),
                 ("InfluenceRelationship", "O1 influences O2", "tc-r3-o1", "tc-r3-o2"),
                 ("InfluenceRelationship", "O2 influences O3", "tc-r3-o2", "tc-r3-o3"),
                 ("AssociationRelationship", "V1 associates S1", "tc-r4-value", "tc-r1-s1"),
                 ("AssociationRelationship", "V1 associates S2", "tc-r4-value", "tc-r1-s2")]))
            rc_valid, valid_j = validate_json(counterexample)
            ck(rc_valid == 0 and valid_j.get("status") == "PASS"
               and valid_j.get("elements") == 13
               and valid_j.get("relationships") == 11
               and valid_j.get("direct_prohibited") == []
               and valid_j.get("not_in_matrix_or_dangling") == []
               and valid_j.get("possible_duplicate_identities") == [],
               "valid ACRP counterexamples pass the production validator without normative flags",
               {"status": valid_j.get("status"), "exit": rc_valid,
                "elements": valid_j.get("elements"),
                "relationships": valid_j.get("relationships"),
                "prohibited": valid_j.get("direct_prohibited"),
                "not_in_matrix_or_dangling": valid_j.get("not_in_matrix_or_dangling"),
                "duplicates": valid_j.get("possible_duplicate_identities")})
            print("  [INFO] valid counterexamples accepted with no normative "
                  "finding: Constraint->Goal Realization, Stakeholder<->Driver "
                  "Association, Meaning associations, Outcome->Outcome Influence, "
                  "and Value<->Stakeholder Association.")

    print(f"\n== production/coherence regression: {checks - fails}/{checks} checks passed ==")
    print(json.dumps({"checks": checks, "passed": checks - fails,
                     "failed": fails,
                     "overall": "PASS" if fails == 0 else "FAIL"}, indent=2))
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())