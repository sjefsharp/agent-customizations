#!/usr/bin/env python3
"""
verify_production.py — production-level semantic validation and architectural
coherence regression for the `archimate` skill.

Exercises the real production implementation (scripts/validate_model.py) on
generated .archimate models and on the immutable AI News Bulletin Motivation
Model (approved manifest), and asserts the architectural-coherence regression
cases defined in references/architectural-coherence.md:

  TC-A  isolated goal G3                -> quality warning, NOT a violation
  TC-B  C2->G5 Realization              -> B.5-permitted, so invisible to
        normative checks; architectural defect (interpretation) requiring
        semantic review, NOT a normative violation
  TC-C  R3 traceability: R3->P4 exists, R3->D3 absent; Requirement->Driver
        serving is not in the B.5 matrix -> representation limitation /
        improvement opportunity, NOT a violation
  TC-D  P1/P2->O1 Realization ('underpins' rationale) -> B.5-permitted, so
        invisible to normative checks; quality warning / possible architectural
        defect pending intent confirmation, NOT a normative violation
  TC-Cx C1->G1 Realization (valid counterexample) -> accepted, no finding
  TC-R1 Stakeholder<->Driver Association       -> accepted, no finding
  TC-R2 Meaning<->Principle/Stakeholder Assoc. -> accepted, no finding
  TC-R3 Outcome->Outcome Influence             -> accepted, no finding
  TC-R4 Value<->Stakeholder Association        -> accepted, no finding

The manifest is only read; the model and approved manifest checksums must not
change. The script writes disposable .archimate files to a temp directory.

Exit 0 iff all production checks and coherence expectations hold; else 1.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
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
    """Build a disposable .archimate model (same fixture builder as the demo)."""
    e = "".join(f'    <element xsi:type="archimate:{t}" name="{n}" id="{i}"></element>\n'
                for t, n, i in elements)
    r = "".join(f'    <element xsi:type="archimate:{t}" name="{n}" id="id-r-{n}" '
                f'source="{s}" target="{tg}"></element>\n'
                for t, n, s, tg in rels)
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


def check(cond, msg, detail=""):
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
        fails += check(cond, msg, detail)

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
            ck(j.get("elements") == 29 and j.get("relationships") == 28,
               "fixture: 29 elements / 28 relationships preserved",
               f"{j.get('elements')}/{j.get('relationships')}")
            ck(j.get("direct_prohibited") == []
               and j.get("not_in_matrix_or_dangling") == []
               and j.get("possible_duplicate_identities") == [],
               "fixture: 0 prohibited / 0 not-in-matrix / 0 duplicate identities",
               {"prohibited": j.get("direct_prohibited"),
                "not_in_matrix": j.get("not_in_matrix_or_dangling"),
                "duplicates": j.get("possible_duplicate_identities")})

            rels = {(r["source"], r["target"]): r for r in manifest["relationships"]}

            # ---- 7. TC-A: G3 isolated -> warning, not violation ----
            g3_refs = [rid for rid, r in rels.items()
                       if r["source"] == "G3" or r["target"] == "G3"]
            conn_txt = j.get("connectivity", {}).get("warnings", [])
            ck(not g3_refs,
               "TC-A: G3 has no incoming/outgoing relationships (isolated)",
               g3_refs)
            ck(any("isolated element" in w and "Understand what is under the hood" in w
                   for w in conn_txt),
               "TC-A: connectivity reports G3 as an isolated element (warning)",
               conn_txt)
            ck(not any(p.get("source") == "G3" or p.get("target") == "G3"
                       for p in j.get("direct_prohibited", [])),
               "TC-A: isolation is NOT reported as a normative violation",
               j.get("direct_prohibited"))

            # ---- 8. TC-B: C2->G5 Realization is B.5-permitted (normatively invisible) ----
            r22 = rels.get(("C2", "G5"))
            ck(r22 is not None and r22["type"] == "Realization",
               "TC-B: fixture contains r22 C2 -> G5 Realization",
               r22)
            ck(not any(p.get("source") == "C2" and p.get("target") == "G5"
                       for p in j.get("direct_prohibited", [])),
               "TC-B: C2->G5 Realization is NOT a B.5 violation (normative-only check passes)",
               j.get("direct_prohibited"))
            print("  [FINDING] TC-B architectural defect (interpretation, not a "
                  "normative violation): C2->G5 Realization is B.5-permitted "
                  "(Constraint is a Requirement subtype; Realization->Goal allowed, "
                  "Example 19) so it is invisible to normative checks and requires "
                  "semantic review per the ACRP.")

            # ---- 9. TC-C: R3 traceability R3->P4 present, R3->D3 absent; serving not permitted ----
            r19 = rels.get(("R3", "P4"))
            r3_to_d3 = [rid for rid, r in rels.items()
                        if r["source"] == "R3" and r["target"] == "D3"]
            ck(r19 is not None and r19["type"] == "Realization",
               "TC-C: fixture contains r19 R3 -> P4 Realization",
               r19)
            ck(not r3_to_d3,
               "TC-C: R3 -> D3 is not a graph relationship (text/properties only)",
               r3_to_d3)
            # Matrix check: Requirement->Driver permits association/influence, not serving.
            matrix_path = os.path.join(HERE, "..", "references",
                                      "relationship_tables.json")
            matrix = json.load(open(matrix_path, encoding="utf-8"))["allowed_relationships"]
            allowed_rd = None
            for e in matrix:
                if e["source"] == "Requirement" and e["target"] == "Driver":
                    allowed_rd = set(e["relationships"])
            ck(allowed_rd is not None and "v" not in allowed_rd,
               "TC-C: Requirement->Driver serving is not in the B.5 matrix "
               "(representation limitation, not a fixable graph edge)",
               allowed_rd)
            print("  [FINDING] TC-C improvement opportunity / representation "
                  "limitation (not a violation): R3->P4 is graphized (r19), "
                  "R3->D3 is text-only; Requirement->Driver serving is not a "
                  "permitted B.5 combination, so no graph edge can be added "
                  "without changing the relationship type.")

            # ---- 10. TC-D: P1/P2->O1 Realization ('underpins' rationale) -----
            # B.5 permits Principle->Outcome Association/Influence/Realization;
            # the rationale says 'underpins', so this is a quality warning /
            # possible architectural defect pending intent confirmation, NOT a
            # normative violation (architectural-coherence.md Case D).
            r13 = rels.get(("P1", "O1"))
            r14 = rels.get(("P2", "O1"))
            matrix_path = os.path.join(HERE, "..", "references",
                                      "relationship_tables.json")
            matrix = json.load(open(matrix_path, encoding="utf-8"))["allowed_relationships"]
            allowed_po = None
            for e in matrix:
                if e["source"] == "Principle" and e["target"] == "Outcome":
                    allowed_po = set(e["relationships"])
            ck(r13 is not None and r13["type"] == "Realization"
               and r14 is not None and r14["type"] == "Realization",
               "TC-D: fixture contains r13 P1->O1 and r14 P2->O1 Realization",
               {"P1->O1": r13, "P2->O1": r14})
            ck("realization" in (allowed_po or set()),
               "TC-D: Principle->Outcome Realization is B.5-permitted",
               allowed_po)
            ck(not any(p.get("source") == "P1" and p.get("target") == "O1"
                       for p in j.get("direct_prohibited", []))
               and not any(p.get("source") == "P2" and p.get("target") == "O1"
                           for p in j.get("direct_prohibited", [])),
               "TC-D: P1/P2->O1 Realization is NOT a normative violation",
               j.get("direct_prohibited"))
            print("  [FINDING] TC-D quality warning / possible architectural "
                  "defect pending intent confirmation (not a normative "
                  "violation): P1/P2->O1 Realization is B.5-permitted, but "
                  "the rationale says the principles 'underpin' the outcome; "
                  "if 'underpins' is intended, Association/Influence may be "
                  "more appropriate (r15 P4->O5 uses 'realises'). No defect "
                  "until intent is confirmed.")

            # ---- 11. Valid counterexamples accepted (TC-Cx, TC-R1..R4) ----
            expected = {
                ("C1", "G1"): "TC-Cx Constraint->Goal Realization (C1->G1)",
                ("S1", "D1"): "TC-R1 Stakeholder->Driver Association",
                ("S1", "D2"): "TC-R1 Stakeholder->Driver Association",
                ("S1", "D3"): "TC-R1 Stakeholder->Driver Association",
                ("S2", "D1"): "TC-R1 Stakeholder->Driver Association",
                ("M1", "P3"): "TC-R2 Meaning->Principle Association",
                ("M1", "S1"): "TC-R2 Meaning->Stakeholder Association",
                ("O1", "O2"): "TC-R3 Outcome->Outcome Influence",
                ("O2", "O3"): "TC-R3 Outcome->Outcome Influence",
                ("V1", "S1"): "TC-R4 Value->Stakeholder Association",
                ("V1", "S2"): "TC-R4 Value->Stakeholder Association",
            }
            bad = []
            for (src, tgt), label in expected.items():
                r = rels.get((src, tgt))
                if r is None:
                    bad.append(f"missing {label}")
                elif any(p.get("source") == src and p.get("target") == tgt
                         for p in j.get("direct_prohibited", [])):
                    bad.append(f"prohibited {label}")
            ck(not bad,
               "valid counterexamples (TC-Cx, TC-R1..TC-R4) are accepted, not flagged",
               bad)
            print("  [INFO] valid counterexamples accepted with no coherence finding: "
                  + ", ".join(expected.values()))

    print(f"\n== production/coherence regression: {checks - fails}/{checks} checks passed ==")
    print(json.dumps({"checks": checks, "passed": checks - fails,
                     "failed": fails,
                     "overall": "PASS" if fails == 0 else "FAIL"}, indent=2))
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())