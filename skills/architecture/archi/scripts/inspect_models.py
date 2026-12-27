#!/usr/bin/env python3
"""
inspect_models.py — normalized signature + diff for ArchiMate .archimate models.

Usage:
  inspect_models.py <model1.archimate> [model2.archimate] [--check]

Prints a normalized semantic signature of model1; if model2 is given, prints
whether their semantic content (identities, types, names, documentation,
properties, folder membership, relationships+source/target direction, views,
layout/bounds and diagram connections) is preserved, listing any differences.

Native .archimate parsing uses LOCAL tag names, not the archimate namespace:
elements/relationships are unprefixed <element> (the type lives in xsi:type),
folders are <folder>, views are <element xsi:type="...ArchimateDiagramModel">,
and diagram children/connections/bounds are unprefixed <child>/
<sourceConnection>/<bounds>. Filtering by the archimate namespace returns zero
view content even when views are populated.

--check exits non-zero if any view has dangling element/relationship refs,
missing bounds, or direction mismatches. This is the reusable native
view/content inspection capability; semantic viewpoint membership and
appropriateness remain the archimate skill's responsibility.
"""

import json
import sys
import xml.etree.ElementTree as ET

XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"


def local(tag):
    """Local name for namespaced or unprefixed XML tags."""
    if not isinstance(tag, str):
        return ""
    return tag.split("}")[-1] if "}" in tag else tag


def local_children(el, name):
    return [c for c in el if local(c.tag) == name]


def local_child(el, name):
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def descendants(el, name):
    """All descendants with local tag `name` (not including el itself).

    Native .archimate stores <sourceConnection> nested INSIDE each <child>
    (DiagramObject), not as a direct child of the view element, so a
    direct-child lookup reports zero connections for every populated view.
    """
    out = []
    for d in el.iter():
        if d is el:
            continue
        if local(d.tag) == name:
            out.append(d)
    return out


def props(el):
    out = {}
    for p in local_children(el, "property"):
        out[p.get("key")] = p.get("value")
    return out


def documentation(el):
    d = local_child(el, "documentation")
    return (d.text or "") if d is not None else ""


def bounds_tuple(el):
    b = local_child(el, "bounds")
    if b is None:
        return None
    return (b.get("x"), b.get("y"), b.get("width"), b.get("height"))


def _type(el):
    t = el.get(XSI) or el.get("type") or ""
    return t.split(":", 1)[1] if ":" in t else t


def signature(path):
    root = ET.parse(path).getroot()
    sig = {
        "model_id": root.get("id"),
        "model_name": root.get("name"),
        "elements": [],
        "views": [],
        "folders": [],
    }

    # Pre-scan all model elements so view-before-element document order
    # cannot produce false dangling-element reports. Views (ArchimateDiagramModel)
    # and relationships are excluded.
    model_element_ids = set()
    for el in root.iter():
        if local(el.tag) != "element":
            continue
        t = _type(el)
        if "Relationship" in t or t == "ArchimateDiagramModel":
            continue
        if el.get("id"):
            model_element_ids.add(el.get("id"))

    # Pre-scan relationships so view connections can be direction-checked even
    # if a view appears before the relationships in document order.
    rel_by_id = {}
    for el in root.iter():
        if local(el.tag) != "element":
            continue
        t = _type(el)
        if "Relationship" in t and el.get("source") and el.get("target"):
            rel_by_id[el.get("id")] = {
                "id": el.get("id"), "type": t,
                "source": el.get("source"), "target": el.get("target"),
            }

    def walk(el, folder_path):
        for child in el:
            tag = local(child.tag)
            if tag == "folder":
                fp = folder_path + [child.get("name")]
                sig["folders"].append((child.get("id"), child.get("name"),
                                       child.get("type"), tuple(fp)))
                walk(child, fp)
            elif tag == "element":
                eid = child.get("id")
                t = _type(child)
                rec = {
                    "id": eid,
                    "type": t,
                    "name": child.get("name"),
                    "doc": documentation(child),
                    "props": tuple(sorted(props(child).items())),
                    "source": child.get("source"),
                    "target": child.get("target"),
                    "folder": folder_path[-1] if folder_path else "",
                }
                if t == "ArchimateDiagramModel":
                    objs = []
                    objmap = {}

                    def collect_objects(view_el, parent=None, out=None, mapping=None):
                        """Recursively collect diagram objects, including nested <child> elements.

                        Native views can contain a diagram object inside another
                        object's <child>. A direct-child-only traversal would omit
                        the nested object from the signature and from objmap, so
                        its bounds change would be invisible and its element
                        reference/connections would not be validated.
                        """
                        if out is None:
                            out = []
                        if mapping is None:
                            mapping = {}
                        for ch in local_children(view_el, "child"):
                            o = {
                                "id": ch.get("id"),
                                "element": ch.get("archimateElement"),
                                "parent": parent,
                                "targetConnections": ch.get("targetConnections"),
                                "bounds": bounds_tuple(ch),
                            }
                            out.append(o)
                            if o["id"]:
                                mapping[o["id"]] = o["element"]
                            collect_objects(ch, o["id"], out, mapping)
                        return out, mapping

                    objs, objmap = collect_objects(child)

                    # Report duplicate object IDs and unattached objects with
                    # their own issue types. Otherwise a duplicate id or an
                    # object with no archimateElement surfaces as a misleading
                    # direction_mismatch with a None element.
                    object_ids = [o["id"] for o in objs if o["id"]]
                    duplicate_ids = sorted({i for i in object_ids
                                            if object_ids.count(i) > 1})
                    unattached_ids = [o["id"] for o in objs
                                      if o["id"] and not o["element"]]
                    duplicate_set = set(duplicate_ids)

                    conns = []
                    mismatches = []
                    for sc in descendants(child, "sourceConnection"):
                        raw = {
                            "id": sc.get("id"),
                            "source": sc.get("source"),
                            "target": sc.get("target"),
                            "relationship": sc.get("archimateRelationship"),
                        }
                        src_el = objmap.get(raw["source"])
                        tgt_el = objmap.get(raw["target"])
                        resolved = dict(raw)
                        resolved["source_element"] = src_el
                        resolved["target_element"] = tgt_el
                        conns.append(resolved)
                        rel = rel_by_id.get(raw["relationship"])
                        if (rel is not None
                                and raw["source"] not in duplicate_set
                                and raw["target"] not in duplicate_set
                                and src_el is not None and tgt_el is not None
                                and (src_el != rel.get("source")
                                     or tgt_el != rel.get("target"))):
                            mismatches.append({
                                "connection": raw["id"],
                                "relationship": raw["relationship"],
                                "source_element": src_el,
                                "target_element": tgt_el,
                                "expected_source": rel.get("source"),
                                "expected_target": rel.get("target"),
                            })

                    element_ids = model_element_ids
                    issues = []
                    for oid in duplicate_ids:
                        issues.append({"type": "duplicate_object_id", "object": oid})
                    for oid in unattached_ids:
                        issues.append({"type": "unattached_object", "object": oid})
                    for o in objs:
                        if o["element"] and o["element"] not in element_ids:
                            issues.append({"type": "dangling_element",
                                           "object": o["id"], "element": o["element"]})
                        if o["bounds"] is None:
                            issues.append({"type": "missing_bounds", "object": o["id"]})
                    for c in conns:
                        for end in ("source", "target"):
                            if c[f"{end}_element"] is None:
                                issues.append({"type": "unresolved_connection_endpoint",
                                               "connection": c["id"], "end": end,
                                               "object": c[end]})
                        if not c["relationship"]:
                            issues.append({"type": "missing_relationship",
                                           "connection": c["id"]})
                        elif c["relationship"] not in rel_by_id:
                            issues.append({"type": "dangling_relationship",
                                           "connection": c["id"],
                                           "relationship": c["relationship"]})

                    sig["views"].append({
                        "id": eid,
                        "name": child.get("name"),
                        "objects": objs,
                        "connections": conns,
                        "direction_mismatches": mismatches,
                        "issues": issues,
                    })
                else:
                    sig["elements"].append(rec)
    walk(root, [])
    sig["elements"].sort(key=lambda r: (r["id"], r["type"]))
    sig["views"].sort(key=lambda v: (v["id"], v["name"]))
    sig["folders"].sort()
    return sig


def diff(a, b, ignore_folders=False):
    lines = []
    if a["model_id"] != b["model_id"]:
        lines.append(f"model id: {a['model_id']} -> {b['model_id']}")
    if a["model_name"] != b["model_name"]:
        lines.append(f"model name: {a['model_name']!r} -> {b['model_name']!r}")

    ae = {e["id"]: e for e in a["elements"]}
    be = {e["id"]: e for e in b["elements"]}
    for eid in sorted(set(ae) | set(be)):
        if eid not in ae:
            lines.append(f"MISSING element {eid} ({be[eid]['type']})")
        elif eid not in be:
            lines.append(f"EXTRA element {eid} ({ae[eid]['type']})")
        else:
            x, y = ae[eid], be[eid]
            for f in ("type", "name", "doc", "props", "source", "target", "folder"):
                if f == "folder" and ignore_folders:
                    continue
                if x[f] != y[f]:
                    lines.append(f"DIFF element {eid} field {f}: {x[f]!r} -> {y[f]!r}")

    av = {v["id"]: v for v in a["views"]}
    bv = {v["id"]: v for v in b["views"]}
    for vid in sorted(set(av) | set(bv)):
        if vid not in av:
            lines.append(f"MISSING view {vid} ({bv[vid]['name']!r})")
        elif vid not in bv:
            lines.append(f"EXTRA view {vid} ({av[vid]['name']!r})")
        else:
            x, y = av[vid], bv[vid]
            if x["name"] != y["name"]:
                lines.append(f"DIFF view {vid} name: {x['name']!r} -> {y['name']!r}")
            if x["objects"] != y["objects"]:
                lines.append(f"DIFF view {vid} diagram objects/bounds")
            if x["connections"] != y["connections"]:
                lines.append(f"DIFF view {vid} connections")
            if x["direction_mismatches"] != y["direction_mismatches"]:
                lines.append(f"DIFF view {vid} direction mismatches: "
                             f"{x['direction_mismatches']} -> {y['direction_mismatches']}")
            if x["issues"] != y["issues"]:
                lines.append(f"DIFF view {vid} issues: {x['issues']} -> {y['issues']}")

    if not ignore_folders:
        af = set(a["folders"]); bf = set(b["folders"])
        for f in sorted(af - bf):
            lines.append(f"MISSING folder {f}")
        for f in sorted(bf - af):
            lines.append(f"EXTRA folder {f}")
    return lines


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--check"]
    check = "--check" in sys.argv
    if len(args) < 1:
        print("usage: inspect_models.py <model1.archimate> [model2.archimate] [--check]",
              file=sys.stderr)
        sys.exit(2)
    def _load(path):
        try:
            return signature(path)
        except ET.ParseError as e:
            print(f"ERROR: invalid XML in {path}: {e}", file=sys.stderr)
            sys.exit(2)
        except OSError as e:
            print(f"ERROR: cannot read {path}: {e}", file=sys.stderr)
            sys.exit(2)

    a = _load(args[0])
    if len(args) == 1:
        if check:
            issues = []
            for v in a["views"]:
                for i in v["issues"]:
                    issues.append((v["name"], i))
                for m in v["direction_mismatches"]:
                    issues.append((v["name"], {"type": "direction_mismatch", **m}))
            if issues:
                print(f"VIEW CHECK: {len(issues)} issue(s)")
                for view, issue in issues:
                    print(f"  - {view}: {issue}")
                sys.exit(1)
            print(f"VIEW CHECK: OK ({len(a['views'])} view(s), all refs/bounds/directions consistent)")
            sys.exit(0)
        print(json.dumps(a, default=str, indent=2))
    else:
        ignore_folders = "--ignore-folders" in args[2:]
        b = _load(args[1])
        d = diff(a, b, ignore_folders)
        if d:
            print("DIFFERENCES:")
            for l in d:
                print(" -", l)
            sys.exit(1)
        print("IDENTICAL: semantic content preserved (identities, types, names, documentation, properties, folders, relationships+source/target direction, views+layout+connections)")
        sys.exit(0)
