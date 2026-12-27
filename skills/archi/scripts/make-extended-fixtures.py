#!/usr/bin/env python3
"""
make-extended-fixtures.py — build schema-valid "extended" models to test
whether standards-based XML import can CREATE new elements/relationships/views.

Usage: make-extended-fixtures.py <fixture.archivate> <out.xml> <outdir>

Produces, in <outdir>:
  extended.archivate   Archi model (fixture + 2 elements + 1 relationship + 1 view)
  extended2.xml        Open Exchange XML (fixture + 2 elements + 1 relationship)
  semantic-probe.xml   Open Exchange XML + a schema-valid but ArchiMate-semantically
                      questionable ServingRelationship (BusinessObject -> BusinessActor)
  dangling.xml         Open Exchange XML with a relationship pointing to a
                      non-existent element id (violates XSD referential integrity)
"""

import os
import re
import sys

def main():
    if len(sys.argv) != 4:
        print("usage: make-extended-fixtures.py <fixture.archivate> <out.xml> <outdir>", file=sys.stderr)
        sys.exit(2)
    fixture, ooxml, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outdir, exist_ok=True)

    fx = open(fixture, encoding="utf-8").read()

    # --- extended.archivate: Archi model with new content appended in correct folders ---
    elems_add = (
        '    <element xsi:type="archimate:BusinessActor" name="Supplier" id="id-e-supplier">\n'
        '      <documentation>A new actor added by the test.</documentation>\n'
        '      <property key="owner" value="tester"/>\n'
        '    </element>\n'
        '    <element xsi:type="archimate:BusinessObject" name="Invoice" id="id-e-invoice">\n'
        '      <documentation>A new business object added by the test.</documentation>\n'
        '    </element>\n'
    )
    rel_add = (
        '    <element xsi:type="archimate:ServingRelationship" name="Order Processing serves Supplier" '
        'id="id-r-serving2" source="id-e-process" target="id-e-supplier"/>\n'
    )
    view_add = (
        '    <element xsi:type="archimate:ArchimateDiagramModel" name="Business Overview 2" id="id-view-business2">\n'
        '      <child xsi:type="archimate:DiagramObject" id="id-dob2-process" archimateElement="id-e-process" targetConnections="id-dconn2">\n'
        '        <bounds x="40" y="40" width="220" height="70"/>\n'
        '      </child>\n'
        '      <child xsi:type="archimate:DiagramObject" id="id-dob2-supplier" archimateElement="id-e-supplier">\n'
        '        <bounds x="40" y="200" width="220" height="70"/>\n'
        '        <sourceConnection xsi:type="archimate:Connection" id="id-dconn2" source="id-dob2-process" '
        'target="id-dob2-supplier" archimateRelationship="id-r-serving2"/>\n'
        '      </child>\n'
        '    </element>\n'
    )
    # insert new elements before the closing of the folder containing 'id-e-order' (Business)
    idx = fx.find("id-e-order")
    close = fx.find("</folder>", idx)
    fx = fx[:close] + elems_add + fx[close:]
    # insert new relationship before the closing of the folder containing 'id-r-access' (Relations)
    ridx = fx.find("id-r-access")
    rclose = fx.find("</folder>", ridx)
    fx = fx[:rclose] + rel_add + fx[rclose:]
    # insert new view before the closing of the folder containing 'id-dconn-influence' (Diagrams)
    vidx = fx.find("id-dconn-influence")
    vclose = fx.find("</folder>", vidx)
    fx = fx[:vclose] + view_add + fx[vclose:]
    open(os.path.join(outdir, "extended.archivate"), "w", encoding="utf-8").write(fx)

    # --- OOXML helpers ---
    def insert_before_close(src, container, addition):
        i = src.find(f"</{container}>")
        return src[:i] + addition + src[i:]

    elems_add_xml = (
        '    <element identifier="id-e-supplier" xsi:type="BusinessActor">\n'
        '      <name>Supplier</name>\n'
        '      <documentation>A new actor added by the test.</documentation>\n'
        '    </element>\n'
        '    <element identifier="id-e-invoice" xsi:type="BusinessObject">\n'
        '      <name>Invoice</name>\n'
        '      <documentation>A new business object added by the test.</documentation>\n'
        '    </element>\n'
    )
    rel_add_xml = (
        '    <relationship identifier="id-r-serving2" source="id-e-process" target="id-e-supplier" xsi:type="Serving">\n'
        '      <name>Order Processing serves Supplier</name>\n'
        '    </relationship>\n'
    )
    src = open(ooxml, encoding="utf-8").read()
    src = insert_before_close(src, "relationships", rel_add_xml)
    open(os.path.join(outdir, "extended2.xml"), "w", encoding="utf-8").write(src)

    # --- extended3.xml: Open Exchange XML + new elements + new relationship +
    #     + new VIEW (view element placed inside <diagrams>, per the XSD
    #     sequence; used to prove standards-based XML import can create views) ---
    extra_view = (
        '      <view identifier="id-view-business2" xsi:type="Diagram">\n'
        '        <name>Business Overview 2</name>\n'
        '        <node identifier="id-dob-supplier" elementRef="id-e-supplier" xsi:type="Element" x="40" y="40" w="220" h="70"/>\n'
        '        <node identifier="id-dob-invoice" elementRef="id-e-invoice" xsi:type="Element" x="40" y="200" w="220" h="70"/>\n'
        '      </view>\n'
    )
    src3 = open(ooxml, encoding="utf-8").read()
    src3 = insert_before_close(src3, "elements", elems_add_xml)
    src3 = insert_before_close(src3, "relationships", rel_add_xml)
    src3 = insert_before_close(src3, "diagrams", extra_view)
    open(os.path.join(outdir, "extended3.xml"), "w", encoding="utf-8").write(src3)

    # semantic probe: ServingRelationship between a BusinessObject and a BusinessActor
    probe_add = (
        '    <relationship identifier="id-r-badserving" source="id-e-order" target="id-e-customer" xsi:type="Serving">\n'
        '      <name>Semantic probe: Serving between BusinessObject and BusinessActor</name>\n'
        '    </relationship>\n'
    )
    src = open(ooxml, encoding="utf-8").read()
    src = insert_before_close(src, "relationships", probe_add)
    open(os.path.join(outdir, "semantic-probe.xml"), "w", encoding="utf-8").write(src)

    # dangling reference: point id-r-access target at a non-existent id
    src = open(ooxml, encoding="utf-8").read()
    src2 = re.sub(
        r'(<relationship identifier="id-r-access"[^>]*target=")id-e-order(")',
        r"\1id-e-dangling\2",
        src,
    )
    open(os.path.join(outdir, "dangling.xml"), "w", encoding="utf-8").write(src2)

    print("extended fixtures written to", outdir)

if __name__ == "__main__":
    main()