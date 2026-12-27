#!/usr/bin/env python3
"""
make-fixture.py — generate a self-contained, deterministic ArchiMate model
(.archimate, ArchiMate 3.0 format) for the verification suite.

Usage: make-fixture.py <output.archimate>

Built from the serialisation patterns observed in official Archi output:
root archimate:model, folders, elements with properties/documentation,
relationships as elements with source/target attributes, and ArchiMate views
as ArchimateDiagramModel elements with DiagramObject children and
sourceConnections. No dependency on any pre-existing project file.
"""

import sys

XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
ARCHIMATE_NS = 'xmlns:archimate="http://www.archimatetool.com/archimate"'

def prop(key, value):
    return f'      <property key="{key}" value="{value}"/>\n'

def folder(name, fid, ftype, inner=""):
    if inner:
        return f'  <folder name="{name}" id="{fid}" type="{ftype}">\n{inner}  </folder>\n'
    return f'  <folder name="{name}" id="{fid}" type="{ftype}"/>\n'

def view(name, vid, objects):
    """objects: (obj_id, element_id, x, y, target_connections, connection_xml_or_empty)"""
    parts = [f'  <element xsi:type="archimate:ArchimateDiagramModel" name="{name}" id="{vid}">\n']
    for oid, eid, x, y, tconn, sconn in objects:
        tc = f' targetConnections="{tconn}"' if tconn else ""
        parts.append(f'    <child xsi:type="archimate:DiagramObject" id="{oid}" archimateElement="{eid}"{tc}>\n')
        parts.append(f'      <bounds x="{x}" y="{y}" width="220" height="70"/>\n')
        if sconn:
            parts.append(sconn)
        parts.append('    </child>\n')
    parts.append('  </element>\n')
    return "".join(parts)

def conn(cid, source_obj, target_obj, rel_id):
    return (f'        <sourceConnection xsi:type="archimate:Connection" id="{cid}" '
            f'source="{source_obj}" target="{target_obj}" archimateRelationship="{rel_id}"/>\n')

def business_folder():
    return (
        f'    <element xsi:type="archimate:BusinessActor" name="Customer" id="id-e-customer">\n'
        f'      <documentation>The end user of the order process.</documentation>\n'
        f'{prop("owner", "tester")}{prop("status", "active")}    </element>\n'
        f'    <element xsi:type="archimate:BusinessActor" name="Client" id="id-e-client">\n'
        f'      <documentation>Orders are placed on behalf of this client.</documentation>\n'
        f'      {prop("owner", "tester")}    </element>\n'
        f'    <element xsi:type="archimate:BusinessProcess" name="Order Processing" id="id-e-process">\n'
        f'      <documentation>Processes incoming orders end to end.</documentation>\n'
        f'      {prop("priority", "high")}    </element>\n'
        f'    <element xsi:type="archimate:BusinessObject" name="Order" id="id-e-order">\n'
        f'      <documentation>A placed order.</documentation>\n'
        f'      {prop("status", "draft")}    </element>\n'
    )

def strategy_folder():
    return (
        f'    <element xsi:type="archimate:Goal" name="Grow Revenue" id="id-e-goal">\n'
        f'      <documentation>Increase annual revenue.</documentation>\n'
        f'      {prop("owner", "tester")}    </element>\n'
    )

def relations_folder():
    return (
        f'    <element xsi:type="archimate:InfluenceRelationship" name="Customer motivates Grow Revenue" id="id-r-influence" source="id-e-customer" target="id-e-goal">\n'
        f'      <documentation>Customer behaviour influences the goal.</documentation>\n'
        f'      {prop("kind", "influence")}    </element>\n'
        f'    <element xsi:type="archimate:ServingRelationship" name="Order Processing serves Client" id="id-r-serving" source="id-e-process" target="id-e-client"/>\n'
        f'    <element xsi:type="archimate:RealizationRelationship" name="Order realizes Order Processing" id="id-r-realization" source="id-e-order" target="id-e-process">\n'
        f'      <documentation>The Order object is realised by the process.</documentation>\n'
        f'      </element>\n'
        f'    <element xsi:type="archimate:AccessRelationship" name="Customer accesses Order" id="id-r-access" source="id-e-customer" target="id-e-order"/>\n'
    )

def diagrams_folder():
    return (
        view("Business Overview", "id-view-business",
             [
              ("id-dob-customer", "id-e-customer", 40, 40, "id-dconn-access", ""),
              ("id-dob-order", "id-e-order", 40, 200, "", conn("id-dconn-access", "id-dob-customer", "id-dob-order", "id-r-access")),
             ])
        + view("Strategy Overview", "id-view-strategy",
             [
              ("id-dob-goal", "id-e-goal", 40, 40, "id-dconn-influence", ""),
              ("id-dob-customer2", "id-e-customer", 40, 200, "", conn("id-dconn-influence", "id-dob-customer2", "id-dob-goal", "id-r-influence")),
             ])
    )

def build():
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<archimate:model {XSI} {ARCHIMATE_NS} name="Controlled Test Model" id="id-test-model" version="5.0.0">\n'
        + folder("Strategy", "id-folder-strategy", "strategy", strategy_folder())
        + folder("Business", "id-folder-business", "business", business_folder())
        + folder("Application", "id-folder-application", "application")
        + folder("Technology &amp; Physical", "id-folder-technology", "technology")
        + folder("Motivation", "id-folder-motivation", "motivation")
        + folder("Implementation &amp; Migration", "id-folder-implementation-migration", "implementation_migration")
        + folder("Other", "id-folder-other", "other")
        + folder("Relations", "id-folder-relations", "relations", relations_folder())
        + folder("Diagrams", "id-folder-diagrams", "diagrams", diagrams_folder())
        + '</archimate:model>\n'
    )

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: make-fixture.py <output.archimate>", file=sys.stderr)
        sys.exit(2)
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        fh.write(build())
    print(f"fixture written: {sys.argv[1]}")