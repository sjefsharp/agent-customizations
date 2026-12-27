#!/usr/bin/env python3
"""
verify_inspect_models.py — production regression tests for the archi skill's
native .archimate view/content inspector (scripts/inspect_models.py).

The inspector is exercised as a production implementation, not mocked:
it parses a real .archimate XML file and is checked for:
  * a populated view with a nested <sourceConnection> is reported with its
    connection(s) and passes --check (regression: the old direct-child lookup
    reported zero connections for every populated view);
  * a view that appears BEFORE its elements does not produce false
    dangling-element reports (pre-scan regression);
  * a dangling relationship reference, a reversed connection direction and a
    missing bounds are each detected by --check with a non-zero exit;
  * duplicate diagram object ids and objects with no archimateElement are
    reported as duplicate_object_id/unattached_object (not direction_mismatch
    with a None element);
  * malformed XML exits 2 with a clean one-line error and no traceback.

Exit 0 iff all checks pass; prints machine-readable summary JSON.
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
INSPECT = os.path.join(HERE, "inspect_models.py")

HEADER = ('<?xml version="1.0" encoding="UTF-8"?>\n'
         '<archimate:model xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
         'xmlns:archimate="http://www.archimatetool.com/archimate" '
         'name="InspectFixture" id="id-m" version="5.0.0">'
         '<folder name="Business" id="id-fb" type="business"/>'
         '<folder name="Views" id="id-fv" type="diagrams"/>')


def model(body):
    return HEADER + body + "</archimate:model>\n"


def view_fixture(order="elements_first", connection=True, dangling_rel=False,
                 reverse=False, no_bounds=False, dangling_element=False,
                 duplicate_id=False, unattached=False,
                 nested=False, nested_dangling=False, nested_reverse=False):
    """Build a small model with one view containing A, B and an access link.

    connection/reverse/no_bounds/dangling_element mutate the single view.
    duplicate_id duplicates the second object id and retargets the link;
    unattached adds a diagram object with no archimateElement.
    nested adds o4 inside o1's <child>; nested_dangling retargets o4 to a
    missing element; nested_reverse adds a second relationship r2 (d->b) and a
    reversed connection o2->o4 so nested-object connections are direction-checked.
    order controls whether the view element precedes the model elements.
    """
    rel = "r-dangling" if dangling_rel else "r1"
    if reverse:
        conn = ('<sourceConnection xsi:type="archimate:Connection" id="c1" '
                'source="o2" target="o1" archimateRelationship="%s"/>' % rel)
    else:
        conn = ('<sourceConnection xsi:type="archimate:Connection" id="c1" '
                'source="o1" target="o2" archimateRelationship="%s"/>' % rel)
    if not connection:
        conn = ""
    bounds1 = "" if no_bounds else '<bounds x="0" y="0" width="100" height="50"/>'
    bounds2 = "" if no_bounds else '<bounds x="200" y="0" width="100" height="50"/>'
    target_element = "missing-id" if dangling_element else "b"
    view = (
        '<element xsi:type="archimate:ArchimateDiagramModel" name="View1" id="v1">'
        '<child xsi:type="archimate:DiagramObject" id="o1" archimateElement="a">'
        f'{bounds1}</child>'
        '<child xsi:type="archimate:DiagramObject" id="o2" '
        f'archimateElement="{target_element}">'
        f'{bounds2}{conn}</child>'
        '</element>'
    )
    if nested:
        # Nest o4 inside o1: a direct-child traversal must not omit it.
        view = view.replace(
            f'{bounds1}</child>',
            f'{bounds1}'
            '<child xsi:type="archimate:DiagramObject" id="o4" archimateElement="d">'
            '<bounds x="10" y="10" width="50" height="40"/></child>'
            '</child>',
            1,
        )
    if nested_dangling:
        view = view.replace('id="o4" archimateElement="d"',
                            'id="o4" archimateElement="missing-id"')
    if nested_reverse:
        # r2 is d -> b, so the expected connection is o4 -> o2; this one is
        # o2 -> o4 and must be reported as a direction mismatch.
        view = view.replace(
            '</element>',
            '<sourceConnection xsi:type="archimate:Connection" id="c2" '
            'source="o2" target="o4" archimateRelationship="r2"/></element>',
            1,
        )
    if duplicate_id:
        # Two children share id o1; the link targets the duplicated id, so the
        # duplicate is reported directly instead of a direction_mismatch(None).
        view = (view.replace('id="o2"', 'id="o1"')
                  .replace('source="o1" target="o2"', 'source="o1" target="o1"'))
    if unattached:
        # A diagram object with no archimateElement must not masquerade as a
        # direction mismatch with a None source/target element.
        view = view.replace(
            '</element>',
            '<child xsi:type="archimate:DiagramObject" id="o3">'
            '<bounds x="0" y="0" width="10" height="10"/></child></element>')
    elements = (
        '<element xsi:type="archimate:BusinessActor" name="A" id="a"/>'
        '<element xsi:type="archimate:BusinessObject" name="B" id="b"/>'
        f'<element xsi:type="archimate:AccessRelationship" name="A accesses B" '
        f'id="r1" source="a" target="b"/>'
    )
    if nested:
        elements += '<element xsi:type="archimate:BusinessObject" name="D" id="d"/>'
    if nested_reverse:
        elements += ('<element xsi:type="archimate:AssociationRelationship" '
                     'name="D associates B" id="r2" source="d" target="b"/>')
    if order == "view_first":
        return model(view + elements)
    return model(elements + view)


def run(path, *args):
    p = subprocess.run([sys.executable, INSPECT, path, *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def check(cond, msg, detail=""):
    print(("  [PASS] " if cond else "  [FAIL] ") + msg)
    if not cond:
        if detail:
            print("         " + detail.replace("\n", "\n         "))
        return 1
    return 0


def main():
    fails = 0
    checks = 0
    with tempfile.TemporaryDirectory(prefix="inspect-models-") as work:
        def w(name, text):
            p = os.path.join(work, name)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            return p

        # 1. Populated view with a nested connection: must report 1 connection and pass.
        good = w("good.archimate", view_fixture())
        rc, out = run(good, "--check")
        checks += 1
        fails += check(rc == 0 and "VIEW CHECK: OK" in out,
                       "populated view with nested sourceConnection passes --check", out)
        rc, out = run(good)
        try:
            sig = json.loads(out)
            nconn = len(sig["views"][0]["connections"])
            nobj = len(sig["views"][0]["objects"])
        except Exception:
            nconn, nobj = -1, -1
        checks += 1
        fails += check(nconn == 1 and nobj == 2,
                       "inspector reports the nested connection (1) and 2 objects",
                       f"connections={nconn} objects={nobj}")

        # 2. View before elements: must not produce false dangling-element reports.
        vf = w("view_first.archimate", view_fixture(order="view_first"))
        rc, out = run(vf, "--check")
        checks += 1
        fails += check(rc == 0 and "VIEW CHECK: OK" in out,
                       "view-before-element document order passes without false dangling",
                       out)

        # 3. Dangling relationship reference must be detected.
        bad = w("bad_dangling.archimate", view_fixture(dangling_rel=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "dangling_relationship" in out,
                       "dangling view relationship is detected (exit 1)", out)

        # 4. Reversed connection direction must be detected.
        bad = w("bad_direction.archimate", view_fixture(reverse=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "direction_mismatch" in out,
                       "reversed connection direction is detected (exit 1)", out)

        # 5. Missing bounds must be detected.
        bad = w("bad_bounds.archimate", view_fixture(no_bounds=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "missing_bounds" in out,
                       "missing diagram bounds are detected (exit 1)", out)

        # 6. Dangling element reference in a view must be detected.
        bad = w("bad_element.archimate", view_fixture(dangling_element=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "dangling_element" in out,
                       "dangling view element reference is detected (exit 1)", out)

        # 7. Duplicate diagram object id must be its own issue, not a
        # direction_mismatch with a None element.
        bad = w("bad_dup_object.archimate", view_fixture(duplicate_id=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "duplicate_object_id" in out,
                       "duplicate diagram object id is reported as its own issue (exit 1)",
                       out)

        # 8. Object with no archimateElement must be reported as unattached,
        # not as a direction_mismatch with a None element.
        bad = w("bad_unattached.archimate", view_fixture(unattached=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "unattached_object" in out,
                       "object with no archimateElement is reported as unattached (exit 1)",
                       out)

        # 9. Malformed XML must exit 2 with a clean error, not a traceback.
        bad = w("bad_xml.archimate", "<archimate:model><broken>")
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 2 and "ERROR: invalid XML" in out
                       and "Traceback" not in out,
                       "malformed XML produces a clean one-line error (exit 2, no traceback)",
                       out)

        # 11. A nested diagram object must appear in the signature with its
        # parent preserved, so a bounds change cannot produce an empty diff.
        nested_ok = w("nested_valid.archimate", view_fixture(nested=True))
        rc, out = run(nested_ok)
        try:
            sig = json.loads(out)
            objs = sig["views"][0]["objects"]
            o4 = next(o for o in objs if o["id"] == "o4")
            ok = len(objs) == 3 and o4["parent"] == "o1" and o4["element"] == "d"
        except Exception:
            ok = False
        checks += 1
        fails += check(ok,
                       "nested diagram object is included with parent containment (3 objects, parent=o1)",
                       out)

        # 12. A nested valid view must still pass --check.
        rc, out = run(nested_ok, "--check")
        checks += 1
        fails += check(rc == 0 and "VIEW CHECK: OK" in out,
                       "nested valid view passes --check", out)

        # 13. A nested object with a dangling element reference must be detected.
        bad = w("nested_dangling.archimate",
                view_fixture(nested=True, nested_dangling=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "dangling_element" in out,
                       "nested object with dangling element reference is detected (exit 1)",
                       out)

        # 14. A connection involving a nested object must be direction-checked.
        bad = w("nested_reverse.archimate",
                view_fixture(nested=True, nested_reverse=True))
        rc, out = run(bad, "--check")
        checks += 1
        fails += check(rc == 1 and "direction_mismatch" in out,
                       "connection involving a nested object is direction-checked (exit 1)",
                       out)

    print(f"\n== inspect_models production regression: {checks - fails}/{checks} checks passed ==")
    print(json.dumps({"checks": checks, "passed": checks - fails,
                     "failed": fails, "overall": "PASS" if fails == 0 else "FAIL"},
                    indent=2))
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())