#!/usr/bin/env python3
"""
validate_model_demo.py — deterministic model-level semantic validation demo.

Generates two disposable .archimate models (a valid one and one with a prohibited
relationship + duplicate identity), runs scripts/validate_model.py on each TWICE
from clean initial states, and asserts:
  * valid model  -> PASS (exit 0), reproducible
  * invalid model-> FAIL (exit 1) with the expected prohibited relationship and
    duplicate-identity finding, reproducible
Also runs the validator on the jArchi fixture and reports (informational) the
BusinessObject->BusinessProcess Realization finding, demonstrating that the
semantic layer catches what the structural/jArchi layer does not.

Exit 0 iff all assertions hold and both runs are reproducible; else 1.
Self-contained: uses only the skill's references + validator + a temp workdir.
"""
import os, sys, subprocess, tempfile, shutil, json

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
VALIDATOR = os.path.join(HERE, "validate_model.py")
FIXTURE_VALID = os.path.join(os.path.dirname(SKILL), "archi", "scripts", "make-fixture-valid.py")

XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
NS = 'xmlns:archimate="http://www.archimatetool.com/archimate"'

def build_model(name, elements, rels, dup=False):
    e = "".join(f'    <element xsi:type="archimate:{t}" name="{n}" id="{i}"></element>\n'
                for t, n, i in elements)
    r = "".join(f'    <element xsi:type="archimate:{t}" name="{n}" id="id-r-{n}" source="{s}" target="{tg}"></element>\n'
                for t, n, s, tg in rels)
    if dup:
        e += '    <element xsi:type="archimate:BusinessActor" name="Customer" id="id-e-customer2"></element>\n'
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<archimate:model {XSI} {NS} name="SemVal {name}" id="id-m" version="5.0.0">\n'
            '  <folder name="Business" id="id-fb" type="business"/>\n'
            '  <folder name="Motivation" id="id-fm" type="motivation"/>\n'
            '  <folder name="Technology" id="id-ft" type="technology"/>\n'
            '  <folder name="Relations" id="id-fr" type="relations"/>\n'
            + e + r + '</archimate:model>\n')

def run_validator(model, *extra):
    p = subprocess.run([sys.executable, VALIDATOR, model, *extra],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def main():
    work = tempfile.mkdtemp(prefix="semval-demo.")
    try:
        valid = os.path.join(work, "valid_clean.archimate")
        invalid = os.path.join(work, "invalid_clean.archimate")
        open(valid, "w").write(build_model("valid",
            [("BusinessActor","Customer","id-e-cust"),("BusinessObject","Order","id-e-order"),
             ("Goal","Grow Revenue","id-e-goal"),("Node","Server","id-e-srv")],
            [("InfluenceRelationship","Customer influences Grow Revenue","id-e-cust","id-e-goal"),
             ("AccessRelationship","Customer accesses Order","id-e-cust","id-e-order")]))
        open(invalid, "w").write(build_model("invalid",
            [("BusinessActor","Customer","id-e-cust"),("BusinessObject","Order","id-e-order"),
             ("Goal","Grow Revenue","id-e-goal"),("Node","Server","id-e-srv")],
            [("InfluenceRelationship","Customer influences Grow Revenue","id-e-cust","id-e-goal"),
             ("AccessRelationship","Customer accesses Order","id-e-cust","id-e-order"),
             ("AssignmentRelationship","Revenue goal assigned to Server","id-e-goal","id-e-srv")],
            dup=True))

        fails = 0
        def assert_condition(cond, msg):
            nonlocal fails
            print(("  [PASS] " if cond else "  [FAIL] ") + msg)
            if not cond: fails += 1

        print("== Model-level semantic validation demo ==")
        # Valid: PASS twice, reproducible
        rc1, o1 = run_validator(valid)
        rc2, o2 = run_validator(valid)
        assert_condition(rc1 == 0, "valid model -> PASS (exit 0)")
        assert_condition(rc1 == rc2 and "STATUS: PASS" in o1 and "STATUS: PASS" in o2,
              "valid model PASS reproducible (run1==run2)")
        # Invalid: FAIL twice, with expected findings
        rc1, o1 = run_validator(invalid)
        rc2, o2 = run_validator(invalid)
        assert_condition(rc1 == 1, "invalid model -> FAIL (exit 1)")
        assert_condition(rc1 == rc2 and "STATUS: FAIL" in o1 and "STATUS: FAIL" in o2,
              "invalid model FAIL reproducible (run1==run2)")
        assert_condition("Goal --i-> Node" in o1 and "allowed=['o']" in o1,
              "invalid model flags the prohibited Goal->Node assignment")
        assert_condition("duplicate" in o1.lower(), "invalid model flags duplicate identity")
        # Impact analysis
        rc, o = run_validator(valid, "--impact", "Customer")
        assert_condition(rc == 0 and "downstream" in o and "BusinessObject" in o,
              "impact analysis: Customer downstream includes BusinessObject")
        # jArchi fixture (informational): semantic layer should flag the Realization
        if os.path.exists(FIXTURE_VALID):
            fx = os.path.join(work, "jfix.archimate")
            subprocess.run([sys.executable, FIXTURE_VALID, fx], capture_output=True)
            rc, o = run_validator(fx)
            print("  [INFO] jArchi fixture validator: " + ("FAIL (flags a prohibited realization — semantic catch)"
                                                     if rc == 1 else "PASS"))
            print("         (documented observation: the fixture's BusinessObject->BusinessProcess "
                  "Realization is not permitted by the encoded matrix; the structural/jArchi "
                  "layer does NOT flag this — semantic layer does. Not silently changing the "
                  "archi skill's fixture.)")
        print(f"\n== RESULT: {'ALL PASS' if fails == 0 else str(fails) + ' FAILURE(S)'} ==")
        return 0 if fails == 0 else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)

if __name__ == "__main__":
    sys.exit(main())
