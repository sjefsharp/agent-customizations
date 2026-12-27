#!/usr/bin/env python3
"""
make-fixture-valid.py — generate a self-contained, deterministic ArchiMate model
that PASSES Archi's model-integrity check (so jArchi model.save() succeeds).

Same structure as make-fixture.py except the Goal ("Grow Revenue") lives in a
Motivation folder instead of the Strategy folder (a Strategy folder must not
contain a Motivation element such as a Goal).

Usage: make-fixture-valid.py <output.archimate>
"""
import os, sys, importlib.util
_HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("mf", os.path.join(_HERE, "make-fixture.py"))
mf = importlib.util.module_from_spec(spec); spec.loader.exec_module(mf)
folder, business_folder, relations_folder, diagrams_folder = mf.folder, mf.business_folder, mf.relations_folder, mf.diagrams_folder
XSI, ARCHIMATE_NS = mf.XSI, mf.ARCHIMATE_NS

def motivation_folder():
    return ('    <element xsi:type="archimate:Goal" name="Grow Revenue" id="id-e-goal">\n'
            '      <documentation>Increase annual revenue.</documentation>\n'
            '      <property key="owner" value="tester"/>\n'
            '    </element>\n')

def strategy_folder():
    # Strategy folder must NOT contain a Goal (Motivation element). Empty (valid).
    return ""

def build():
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<archimate:model {XSI} {ARCHIMATE_NS} name="Controlled Test Model" id="id-test-model" version="5.0.0">\n'
        + folder("Strategy", "id-folder-strategy", "strategy", strategy_folder())
        + folder("Motivation", "id-folder-motivation", "motivation", motivation_folder())
        + folder("Business", "id-folder-business", "business", business_folder())
        + folder("Relations", "id-folder-relations", "relations", relations_folder())
        + folder("Diagrams", "id-folder-diagrams", "diagrams", diagrams_folder())
        + '</archimate:model>\n'
    )

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: make-fixture-valid.py <output.archimate>", file=sys.stderr); sys.exit(2)
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        fh.write(build())
    print(f"valid fixture written: {sys.argv[1]}")