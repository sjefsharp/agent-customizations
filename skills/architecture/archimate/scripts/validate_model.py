#!/usr/bin/env python3
"""
validate_model.py — model-level ArchiMate semantic validation.

Operationalises the archimate skill's semantic rules on a real, saved .archimate
model (Archi 5 native XML). This is the SEMANTIC layer, distinct from the
technical/jArchi layer:

  * DIRECT relationships   -> checked against the B.5 allowed-combination matrix
                             (references/relationship_tables.json).
  * DERIVED relationships  -> computed from explicit chains per B.2-B.3
                             (references/derivation.json: DR/PDR) with B.4
                             restrictions. The engine uses rule-specific
                             directionality/traversal (r2.source == r1.target
                             for in-line chains; the opposing patterns for
                             DR4/DR6/PDR2/PDR4/PDR5/PDR11), applies B.4 R1-R16,
                             and reports each derivation with its rule, certainty,
                             B.4 status and provenance. PDR12 is handled as a
                             grouping fan-out (aggregation/composition + realization/
                             assignment from a Grouping element).
  * RULE SUPPORT           -> every rule in derivation.json is marked implemented
                             or unsupported; unverified rules are reported
                             separately. B.2-B.4 are authoritative; the B.5 matrix
                             is an implementation export, not independent
                             normative verification of every cell.
  * DUPLICATE IDENTITY     -> same (type, name) detected for review.
  * IMPACT ANALYSIS        -> transitive upstream/downstream dependency closure
                             for a given element.
  * CONNECTIVITY/COMPONENTS -> optional --connectivity report: components, isolated
                             nodes, degree distribution. Connectivity is a heuristic
                             quality signal, not a normative failure. Use
                             --strict-connectivity to make warnings exit non-zero.

IMPORTANT / PROVENANCE: the B.5 matrix used here is a **direct verified export of
official Archi `relationships.xml` v3.2** (`references/relationship_tables.json`,
3,844 entries, set-equal to the official file, 0 differences).
`relationships-keys.xml` confirms the letter encoding; `archimate.ecore` carries the
element/relationship type definitions. C226 B.5 remains the normative authority for
permitted combinations; `references/b5_reconciliation.json` documents the corrected
transposed-orientation reconciliation (720/720 exact, 0 genuine content differences;
pp. 166-171 text-only pages remain partially unreconciled). "Prohibited" here means
"not permitted by the encoded matrix", not "proven prohibited by an authoritative
3.2 transcription".

Exit codes: 0 = no prohibited direct relationships (and no strict-connectivity
failure); 1 = at least one prohibited direct relationship, or strict-connectivity
failure; 2 = usage/parse error. Duplicate identities are review flags, not
automatic exit-1 failures.

Usage:
  validate_model.py <model.archimate> [--impact <elementName>] [--json]
                  [--connectivity] [--strict-connectivity]
"""
import sys, os, json, argparse
import xml.etree.ElementTree as ET
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
MATRIX = os.path.join(SKILL, "references", "relationship_tables.json")
DERIV = os.path.join(SKILL, "references", "derivation.json")

XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"

# relationship xsi:type suffix -> letter code (per spec B.5 legend)
REL_CODE = {
    "AccessRelationship": "a",
    "CompositionRelationship": "c",
    "FlowRelationship": "f",
    "AggregationRelationship": "g",
    "AssignmentRelationship": "i",
    "InfluenceRelationship": "n",
    "AssociationRelationship": "o",
    "RealizationRelationship": "r",
    "SpecializationRelationship": "s",
    "TriggeringRelationship": "t",
    "ServingRelationship": "v",
}

# Derivation rule categories (structural excludes specialization: DR1/PDR1-
# PDR4 handle specialization; DR2 structural chaining uses i/g/c/r).
STRUCT = {"i", "g", "c", "r"}                 # assignment, aggregation, composition, realization
DEP = {"o", "n", "a", "v"}                    # association, influence, access, serving
DYNAMIC = {"f", "t"}                          # flow, triggering
ANY_NON_SPEC = STRUCT | DEP | DYNAMIC
STRUCT_ORDER = {"r": 0, "i": 1, "g": 2, "c": 3}
DEP_ORDER = {"o": 0, "n": 1, "a": 2, "v": 3}

MOTIVATION_TYPES = {
    "Stakeholder", "Driver", "Assessment", "Goal", "Outcome", "Principle",
    "Requirement", "Constraint", "Meaning", "Value",
}
STRATEGY_TYPES = {"Resource", "Capability", "ValueStream", "CourseOfAction"}
IM_TYPES = {"WorkPackage", "Deliverable", "ImplementationEvent", "Plateau", "Gap"}
CORE_TYPES = {
    "BusinessActor", "BusinessRole", "BusinessCollaboration", "BusinessProcess",
    "BusinessFunction", "BusinessInteraction", "BusinessService", "BusinessEvent",
    "BusinessObject", "BusinessInterface", "Contract", "Representation", "Product",
    "ApplicationComponent", "ApplicationCollaboration", "ApplicationFunction",
    "ApplicationProcess", "ApplicationInteraction", "ApplicationService",
    "ApplicationInterface", "DataObject", "Artifact", "Node", "Device",
    "SystemSoftware", "TechnologyCollaboration", "CommunicationNetwork",
    "DistributionNetwork", "Path", "TechnologyService", "TechnologyProcess",
    "TechnologyFunction", "TechnologyInteraction", "TechnologyEvent",
    "TechnologyInterface", "Equipment", "Facility", "Material", "Location",
}
PASSIVE_TYPES = {
    "BusinessObject", "DataObject", "Artifact", "Object", "Contract",
    "Representation", "Product", "Material",
}

IMPLEMENTED_RULES = {
    "DR1", "DR2", "DR3", "DR4", "DR5", "DR6", "DR7", "DR8",
    "PDR1", "PDR2", "PDR3", "PDR4", "PDR5", "PDR6", "PDR7", "PDR8",
    "PDR9", "PDR10", "PDR11", "PDR12",
}


def local(tag):
    return tag.split("}")[-1] if isinstance(tag, str) and "}" in tag else (tag or "")


def local_children(el, name):
    return [c for c in el if local(c.tag) == name]


def local_child(el, name):
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def load_matrix():
    d = json.load(open(MATRIX, encoding="utf-8"))
    m = {}
    for e in d["allowed_relationships"]:
        raw = e.get("relations_raw") or ""
        m[(e["source"], e["target"])] = set(raw)
    return m, d


def load_deriv():
    d = json.load(open(DERIV, encoding="utf-8"))
    valid = {r["id"]: r for r in d["valid_derivations"]}
    potential = {r["id"]: r for r in d["potential_derivations"]}
    return valid, potential, d


def parse_model(path):
    """Return (elements dict id->{type,name,documentation,props}, relationships list).

    .archimate stores model elements/relationships as unprefixed <element> tags
    (the archimate type lives in xsi:type); folders are <folder>; views are
    <element xsi:type="...ArchimateDiagramModel">. Parse by local tag name, not
    namespace: native files use unprefixed child elements.
    """
    tree = ET.parse(path)
    root = tree.getroot()
    elements = {}
    relationships = []
    for el in root.iter():
        tag = local(el.tag)
        if tag != "element":
            continue
        tt = el.get(XSI) or ""
        suffix = tt.split(":")[-1] if tt else ""
        sid = el.get("id")
        if not sid:
            continue
        props = {p.get("key"): p.get("value") for p in local_children(el, "property")}
        doc_el = local_child(el, "documentation")
        documentation = (doc_el.text or "") if doc_el is not None else ""
        if "Relationship" in suffix and (el.get("source") and el.get("target")):
            relationships.append({
                "id": sid, "type": suffix, "code": REL_CODE.get(suffix),
                "source": el.get("source"), "target": el.get("target"),
                "name": el.get("name", ""), "props": props,
            })
        elif suffix == "ArchimateDiagramModel":
            continue  # view, not a model element
        else:
            elements[sid] = {
                "type": suffix, "name": el.get("name", ""),
                "documentation": documentation, "props": props,
            }
    return elements, relationships


def elem_name(elements, eid):
    e = elements.get(eid)
    return e["type"] if e else None


def concept_name(elements, relationship_ids, eid):
    """Resolve an endpoint to its ArchiMate type.

    Relationship IDs are concepts of type "Relationship" (the matrix permits
    element-to-Relationship associations), so they must not be reported as
    dangling merely because they are not in the element-only dictionary.
    """
    if eid in elements:
        return elements[eid]["type"]
    if eid in relationship_ids:
        return "Relationship"
    return None


def domain_of(type_name):
    if type_name in MOTIVATION_TYPES:
        return "Motivation"
    if type_name in STRATEGY_TYPES:
        return "Strategy"
    if type_name in IM_TYPES:
        return "Implementation & Migration"
    if type_name in CORE_TYPES:
        return "Core"
    if type_name == "Grouping":
        return "Grouping"
    if type_name == "Relationships":
        return "Relationships"
    return "Unknown"


def is_passive(type_name):
    return type_name in PASSIVE_TYPES


def weakest(codes, order):
    return min(codes, key=lambda x: order.get(x, 99))


def b4_issues(ds_type, dt_type, code, chain_start_type, chain_middle_type, chain_end_type,
              skip_r15_r16=False):
    """Return B.4 restriction IDs that prohibit a derived relationship.

    ds/dt are the derived source/target types; the chain arguments are the
    original three elements used by R15/R16. R1-R14 use the derived endpoints.
    """
    issues = []
    sd, ed = domain_of(ds_type), domain_of(dt_type)

    # R1-R6: domain restrictions on the derived relationship.
    if sd in {"Implementation & Migration", "Core", "Strategy"} and ed == "Motivation":
        if code not in {"i", "r", "n", "o"}:
            issues.append("R1")
    if sd == "Motivation" and ed in {"Implementation & Migration", "Core", "Strategy"}:
        if code != "o":
            issues.append("R2")
    if sd in {"Implementation & Migration", "Core"} and ed == "Strategy":
        if code not in {"r", "o"}:
            issues.append("R3")
    if sd == "Strategy" and ed in {"Implementation & Migration", "Core"}:
        if code != "o":
            issues.append("R4")
    if sd == "Implementation & Migration" and ed == "Core":
        if code not in {"r", "o"}:
            issues.append("R5")
    if sd == "Core" and ed == "Implementation & Migration":
        if code not in {"i", "o"}:
            issues.append("R6")

    # R7-R9: Grouping/Location/Plateau vs Relationships.
    if ds_type in {"Grouping", "Location", "Plateau"} and dt_type == "Relationships":
        if code not in {"c", "g", "o"}:
            issues.append("R7")
    if ds_type not in {"Grouping", "Location", "Plateau"} and dt_type == "Relationships":
        if code != "o":
            issues.append("R8")
    if ds_type == "Relationships":
        if code != "o":
            issues.append("R9")

    # R10-R14: passive-structure / influence / access restrictions.
    if code == "n" and ed != "Motivation":
        issues.append("R10")
    if code == "a" and not is_passive(dt_type):
        issues.append("R11")
    if not is_passive(ds_type) and is_passive(dt_type) and code not in {"a", "i", "o"}:
        issues.append("R12")
    if is_passive(ds_type) and is_passive(dt_type) and code not in {"r", "o"}:
        issues.append("R13")
    if is_passive(ds_type) and not is_passive(dt_type) and code not in {"r", "n", "o"}:
        issues.append("R14")

    # R15/R16: third-element domain restrictions (original chain).
    if not skip_r15_r16:
        sdom, mdom, edom = (domain_of(chain_start_type), domain_of(chain_middle_type),
                            domain_of(chain_end_type))
        if mdom not in {sdom, edom} and not (
            sdom == "Implementation & Migration" and mdom == "Core"
            and edom in {"Motivation", "Strategy"}
        ):
            issues.append("R15")
        if (sdom == "Implementation & Migration"
                and edom in {"Motivation", "Strategy"}
                and chain_middle_type in {"Location", "Grouping"}):
            issues.append("R16")
    return issues


def chain_for(r1, r2, rule):
    """Return the original three-element chain (start, middle, end) for a rule.

    In-line rules traverse r1 then r2 (a -> b -> c). Opposing-rule patterns
    share the middle element b but traverse the second relationship in the
    opposite direction, so using r2.target as the end would collapse the chain
    to a single element and hide B.4 R15/R16. Each pattern is resolved
    explicitly so provenance and B.4 domain checks use the real chain.
    """
    if rule in {"DR1", "DR2", "DR3", "DR5", "DR7", "DR8",
                "PDR1", "PDR7", "PDR8", "PDR10"}:
        return r1["source"], r1["target"], r2["target"]
    if rule in {"PDR3", "PDR6", "PDR9"}:
        # r1 = a->b and r2 = a->c share source a; the derivation is b->c,
        # but the B.4 chain is b->a->c, with the shared source as middle.
        return r1["target"], r1["source"], r2["target"]
    if rule in {"DR4", "DR6", "PDR2", "PDR11"}:
        # r1 = a->b, r2 = c->b; the chain is a->b->c (r2 traversed backwards).
        return r1["source"], r1["target"], r2["source"]
    if rule in {"PDR4", "PDR5"}:
        # r1 = a->b, r2 = c->a; the chain is c->a->b.
        return r2["source"], r1["source"], r1["target"]
    raise ValueError(f"unknown derivation rule: {rule}")


def derive_pair(r1, r2, elements, matrix, meta):
    """Apply the B.2-B.3 rule patterns to one ordered pair (r1 then r2).

    r1 = a->b, r2 = b->c for in-line rules; the opposing rules use
    r2 = c->b or q(a,c) patterns exactly as recorded in derivation.json.
    `elements` is the concept map: model elements plus relationship concepts
    (type "Relationship") so relationship-to-relationship endpoints resolve
    instead of raising KeyError.
    Returns a list of candidate derivation dicts (usually 0 or 1).
    """
    c1, c2 = r1["code"], r2["code"]
    if c1 is None or c2 is None:
        return []
    a, b, c = r1["source"], r1["target"], r2["target"]
    matches = []

    def emit(rule, ds, dt, code, certainty, extra=None):
        # Resolve the original three-element chain for this orientation before
        # applying B.4; provenance must record the chain, not the derived edge.
        cs, cm, ce = chain_for(r1, r2, rule)
        if code not in {"r", "n"} and any(
                elements[node]["type"] == "Grouping" for node in (cs, cm, ce)):
            return
        issues = b4_issues(
            elements[ds]["type"], elements[dt]["type"], code,
            elements[cs]["type"], elements[cm]["type"], elements[ce]["type"],
        )
        d = {
            "source": ds, "target": dt, "derived": code, "rule": rule,
            "certainty": certainty, "via": [r1["id"], r2["id"]],
            "start": cs, "middle": cm, "end": ce,
            "b4_restrictions": issues,
            "status": "prohibited" if issues else certainty,
        }
        if extra:
            d.update(extra)
        matches.append(d)

    # DR1: specialization transitivity.
    if c1 == "s" and c2 == "s" and r2["source"] == r1["target"]:
        emit("DR1", a, c, "s", "valid")
    # DR2: structural then structural -> weakest.
    if c1 in STRUCT and c2 in STRUCT and r2["source"] == r1["target"]:
        emit("DR2", a, c, weakest([c1, c2], STRUCT_ORDER), "valid")
    # DR3: structural then dependency (in line).
    if c1 in STRUCT and c2 in DEP and r2["source"] == r1["target"]:
        emit("DR3", a, c, c2, "valid")
    # DR4: structural then opposing dependency (both target b) -> c->a.
    if (c1 in STRUCT and c2 in DEP and r2["target"] == r1["target"]
            and r2["source"] != r1["source"]):
        emit("DR4", r2["source"], r1["source"], c2, "valid")
    # DR5: structural then dynamic (in line).
    if c1 in STRUCT and c2 in DYNAMIC and r2["source"] == r1["target"]:
        emit("DR5", a, c, c2, "valid")
    # DR6: structural then opposing flow (both target b) -> c->a flow.
    if (c1 in STRUCT and c2 == "f" and r2["target"] == r1["target"]
            and r2["source"] != r1["source"]):
        emit("DR6", r2["source"], r1["source"], "f", "valid")
    # DR7: triggering then structural (in line) -> triggering a->c.
    if c1 == "t" and c2 in STRUCT and r2["source"] == r1["target"]:
        emit("DR7", a, c, "t", "valid")
    # DR8: triggering then triggering (in line).
    if c1 == "t" and c2 == "t" and r2["source"] == r1["target"]:
        emit("DR8", a, c, "t", "valid")

    # PDR1: specialization then anything (in line).
    if c1 == "s" and c2 in ANY_NON_SPEC and r2["source"] == r1["target"]:
        emit("PDR1", a, c, c2, "potential")
    # PDR2: specialization then opposing dependency/dynamic (both target b).
    if (c1 == "s" and c2 in ANY_NON_SPEC and r2["target"] == r1["target"]
            and r2["source"] != r1["source"]):
        emit("PDR2", r2["source"], r1["source"], c2, "potential")
    # PDR3: specialization then anything sharing the source a -> b->c.
    if c1 == "s" and c2 in ANY_NON_SPEC and r2["source"] == r1["source"]:
        emit("PDR3", r1["target"], r2["target"], c2, "potential")
    # PDR4: specialization then anything opposing at a (q targets a) -> c->b.
    if (c1 == "s" and c2 in ANY_NON_SPEC and r2["target"] == r1["source"]
            and r2["source"] != r1["target"]):
        emit("PDR4", r2["source"], r1["target"], c2, "potential")
    # PDR5: structural then dependency opposing at a (q targets a) -> c->b.
    if (c1 in STRUCT and c2 in DEP and r2["target"] == r1["source"]
            and r2["source"] != r1["target"]):
        emit("PDR5", r2["source"], r1["target"], c2, "potential")
    # PDR6: structural then dependency sharing the source a -> b->c.
    if c1 in STRUCT and c2 in DEP and r2["source"] == r1["source"]:
        emit("PDR6", r1["target"], r2["target"], c2, "potential")
    # PDR7: dependency then dependency (in line) -> weakest.
    if c1 in DEP and c2 in DEP and r2["source"] == r1["target"]:
        emit("PDR7", a, c, weakest([c1, c2], DEP_ORDER), "potential")
    # PDR8: flow then structural (in line) -> flow a->c.
    if c1 == "f" and c2 in STRUCT and r2["source"] == r1["target"]:
        emit("PDR8", a, c, "f", "potential")
    # PDR9: structural then dynamic sharing the source a -> b->c.
    if c1 in STRUCT and c2 in DYNAMIC and r2["source"] == r1["source"]:
        emit("PDR9", r1["target"], r2["target"], c2, "potential")
    # PDR10: flow then flow (in line).
    if c1 == "f" and c2 == "f" and r2["source"] == r1["target"]:
        emit("PDR10", a, c, "f", "potential")
    # PDR11: triggering then opposing structural (both target b) -> a->c triggering.
    if (c1 == "t" and c2 in STRUCT and r2["target"] == r1["target"]
            and r2["source"] != r1["source"]):
        emit("PDR11", r1["source"], r2["source"], "t", "potential")
    return matches


def derive_grouping_pdrs(elements, relationships, matrix):
    """PDR12: grouping fan-out. p(b,a): aggregation/composition and
    q(b,c): realization/assignment, with b a Grouping element, may derive
    r(a,c):T if the matrix allows T from a to c. B.4 R15/R16 are skipped for
    this grouping-specific exemption; R1-R14 still apply.
    """
    out = []
    for g_id, g in elements.items():
        if g["type"] != "Grouping":
            continue
        for r1 in relationships:
            if r1["source"] != g_id or r1["code"] not in {"g", "c"}:
                continue
            a = r1["target"]
            for r2 in relationships:
                if r2["source"] != g_id or r2["code"] not in {"r", "i"}:
                    continue
                c = r2["target"]
                allowed = matrix.get((elements[a]["type"], elements[c]["type"]))
                if not allowed or r2["code"] not in allowed:
                    continue
                issues = b4_issues(
                    elements[a]["type"], elements[c]["type"], r2["code"],
                    elements[a]["type"], "Grouping", elements[c]["type"],
                    skip_r15_r16=True,
                )
                out.append({
                    "source": a, "target": c, "derived": r2["code"],
                    "rule": "PDR12", "certainty": "potential",
                    "via": [r1["id"], r2["id"]],
                    "start": a, "middle": g_id, "end": c,
                    "grouping": g_id, "b4_restrictions": issues,
                    "status": "prohibited" if issues else "potential",
                })
    return out


def derive_all(relationships, elements, matrix, meta):
    # Relationship endpoints are concepts too: resolve them as "Relationship"
    # so derivation does not assume every endpoint is a model element.
    concepts = dict(elements)
    for r in relationships:
        concepts.setdefault(r["id"], {
            "id": r["id"], "type": "Relationship", "name": r["name"],
            "documentation": "", "props": {},
        })
    relationships = [
        rel for rel in relationships
        if rel["source"] in concepts and rel["target"] in concepts
    ]
    candidates = []
    for r1 in relationships:
        if r1["code"] is None:
            continue
        for r2 in relationships:
            if r2["id"] == r1["id"] or r2["code"] is None:
                continue
            candidates.extend(derive_pair(r1, r2, concepts, matrix, meta))
    candidates.extend(derive_grouping_pdrs(concepts, relationships, matrix))

    # Deduplicate by derived endpoint/type/rule; prefer valid over potential
    # over prohibited, then the lower rule id.
    priority = {"valid": 0, "potential": 1, "prohibited": 2}
    best = {}
    for d in candidates:
        key = (d["source"], d["target"], d["derived"], d["rule"])
        if key not in best:
            best[key] = d
            continue
        cur = best[key]
        if (priority.get(d["status"], 9), d["rule"]) < (priority.get(cur["status"], 9), cur["rule"]):
            best[key] = d
    deduped = list(best.values())

    # Also collapse multiple rules producing the same endpoint/type, keeping
    # the strongest status and recording the alternative rules.
    by_result = {}
    for d in deduped:
        key = (d["source"], d["target"], d["derived"])
        by_result.setdefault(key, []).append(d)
    result = []
    for key, ds in by_result.items():
        ds.sort(key=lambda d: (priority.get(d["status"], 9), d["rule"]))
        chosen = dict(ds[0])
        chosen["also_rules"] = [d["rule"] for d in ds[1:] if d["rule"] != chosen["rule"]]
        result.append(chosen)
    result.sort(key=lambda d: (d["rule"], d["source"], d["target"]))

    catalog = [r["id"] for r in meta["valid_derivations"] + meta["potential_derivations"]]
    unsupported = sorted(set(catalog) - IMPLEMENTED_RULES)
    rule_support = {
        "catalog_rules": len(catalog),
        "implemented_rules": len(IMPLEMENTED_RULES & set(catalog)),
        "unsupported_rules": unsupported,
        "unverified_rules": [],
        "note": "B.2-B.4 are authoritative; the B.5 matrix is an implementation export, not independent normative verification of every cell.",
    }
    return result, rule_support


def analyze_connectivity(elements, relationships):
    adj = {eid: set() for eid in elements}
    for r in relationships:
        if r["source"] in adj and r["target"] in adj:
            adj[r["source"]].add(r["target"])
            adj[r["target"]].add(r["source"])
    seen = set()
    comps = []
    for eid in elements:
        if eid in seen:
            continue
        stack = [eid]
        comp = set()
        while stack:
            n = stack.pop()
            if n in comp:
                continue
            comp.add(n)
            seen.add(n)
            stack.extend(adj[n] - comp)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    isolated = sorted(eid for c in comps if len(c) == 1 for eid in c)
    deg = {eid: len(adj[eid]) for eid in elements}
    dist = defaultdict(int)
    for d in deg.values():
        dist[d] += 1
    labels = {eid: f"{elements[eid]['type']} '{elements[eid]['name']}'" for eid in elements}
    return {
        "component_count": len(comps),
        "components": [
            {"size": len(c), "elements": sorted(c), "labels": [labels[e] for e in sorted(c)]}
            for c in comps
        ],
        "isolated": isolated,
        "isolated_labels": [labels[e] for e in isolated],
        "degree_distribution": dict(sorted(dist.items())),
        "warnings": [
            f"isolated element: {labels[e]}" for e in isolated
        ] + [
            f"disconnected component of size {len(c)}: {[labels[e] for e in sorted(c)]}"
            for c in comps if len(c) > 1 and len(comps) > 1
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--impact", default=None, help="element name for dependency/impact analysis")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--connectivity", action="store_true",
                    help="include deterministic connectivity/component analysis (heuristic warning)")
    ap.add_argument("--strict-connectivity", action="store_true",
                    help="exit 1 when connectivity warnings exist (used by CI)")
    args = ap.parse_args()

    if not os.path.exists(args.model):
        print(f"ERROR: model not found: {args.model}", file=sys.stderr)
        sys.exit(2)
    matrix, _meta = load_matrix()
    valid_rules, potential_rules, deriv_meta = load_deriv()

    elements, relationships = parse_model(args.model)
    relationship_ids = {r["id"] for r in relationships}

    direct_violations = []
    not_in_matrix = []
    for r in relationships:
        if r["code"] is None:
            not_in_matrix.append({"id": r["id"], "name": r["name"], "type": r["type"],
                                 "note": "unknown/unmapped relationship type"})
            continue
        src = concept_name(elements, relationship_ids, r["source"])
        tgt = concept_name(elements, relationship_ids, r["target"])
        if src is None or tgt is None:
            not_in_matrix.append({"id": r["id"], "name": r["name"], "note": "dangling source/target"})
            continue
        allowed = matrix.get((src, tgt))
        if allowed is None:
            not_in_matrix.append({"id": r["id"], "name": r["name"], "source": src,
                                 "target": tgt, "rel": r["code"],
                                 "note": "no matrix entry for this pair (needs review)"})
        elif r["code"] not in allowed:
            direct_violations.append({"id": r["id"], "name": r["name"], "source": src,
                                      "target": tgt, "rel": r["code"],
                                      "allowed": sorted(allowed),
                                      "note": "PROHIBITED by encoded B.5 matrix"})

    seen = defaultdict(list)
    for eid, e in elements.items():
        seen[(e["type"], e["name"])].append(eid)
    duplicates = [{"type": t, "name": n, "ids": ids}
                  for (t, n), ids in seen.items() if len(ids) > 1]

    derived, rule_support = derive_all(relationships, elements, matrix, deriv_meta)

    impact = None
    if args.impact:
        target_id = None
        for eid, e in elements.items():
            if e["name"] == args.impact:
                target_id = eid
                break
        if target_id is None:
            print(f"ERROR: impact target '{args.impact}' not found", file=sys.stderr)
            sys.exit(2)

        def closure(start, adj):
            seen_nodes, stack = set(), [start]
            while stack:
                n = stack.pop()
                for m in adj.get(n, []):
                    if m not in seen_nodes:
                        seen_nodes.add(m)
                        stack.append(m)
            return seen_nodes

        # Build dependency adjacency (serving/access/flow/triggering/realization/
        # assignment/influence). Influence is a dependency relationship and
        # must be part of the impact closure (regression: it was omitted,
        # so Goal was missing from Customer's downstream).
        out_dep = {eid: [] for eid in elements}
        in_dep = {eid: [] for eid in elements}
        for r in relationships:
            if r["code"] in {"v", "a", "f", "t", "r", "i", "n"} and r["source"] in elements and r["target"] in elements:
                out_dep[r["source"]].append(r["target"])
                in_dep[r["target"]].append(r["source"])
        downstream = closure(target_id, out_dep) - {target_id}
        upstream = closure(target_id, in_dep) - {target_id}
        impact = {
            "target": args.impact,
            "downstream_count": len(downstream),
            "upstream_count": len(upstream),
            "downstream": sorted(elem_name(elements, x) or x for x in downstream),
            "upstream": sorted(elem_name(elements, x) or x for x in upstream),
        }

    conn = None
    if args.connectivity or args.strict_connectivity:
        conn = analyze_connectivity(elements, relationships)

    hard_fail = bool(direct_violations)
    strict_fail = bool(
        args.strict_connectivity and conn is not None
        and (conn["component_count"] > 1 or conn["isolated"])
    )
    result = {
        "model": os.path.basename(args.model),
        "elements": len(elements),
        "relationships": len(relationships),
        "direct_prohibited": direct_violations,
        "not_in_matrix_or_dangling": not_in_matrix,
        "possible_duplicate_identities": duplicates,
        "derived_relationships": derived,
        "rule_support": rule_support,
        "impact": impact,
        "connectivity": conn,
        "status": "FAIL" if hard_fail else "PASS",
        "connectivity_status": (
            "FAIL" if strict_fail else ("WARNINGS" if conn and conn["warnings"] else "OK")
        ) if conn is not None else None,
        "note": "Direct relationships enforced against the direct verified export of official Archi `relationships.xml` v3.2 (C226 B.5 remains the normative authority; corrected transposed orientation reconciles 720/720, 0 genuine content differences — see `references/b5_reconciliation.json`). Duplicate identity is a review flag (interpretation-level). Connectivity is a heuristic quality signal, not a normative violation unless --strict-connectivity is used.",
    }
    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        print(f"Model: {result['model']}  elements={result['elements']} relationships={result['relationships']}")
        print(f"Direct PROHIBITED: {len(direct_violations)}")
        for v in direct_violations:
            print(f"  - {v['source']} --{v['rel']}-> {v['target']}  ({v['name']}); allowed={v['allowed']}")
        print(f"Not-in-matrix / dangling: {len(not_in_matrix)}")
        for n in not_in_matrix:
            print(f"  - {n.get('source','?')} --{n.get('rel','?')}--> {n.get('target','?')} ({n.get('name','')}): {n['note']}")
        print(f"Possible duplicate identities: {len(duplicates)}")
        for d in duplicates:
            print(f"  - {d['type']}/'{d['name']}' ids={d['ids']}")
        print(f"Rule support: {rule_support['implemented_rules']}/{rule_support['catalog_rules']} implemented; "
              f"unsupported={rule_support['unsupported_rules']}; unverified={rule_support['unverified_rules']}")
        print(f"Derived relationships: {len(derived)}")
        for d in derived[:30]:
            print(f"  - {d['source']} --{d['derived']}-> {d['target']} [{d['rule']}/{d['certainty']}/{d['status']}] "
                  f"b4={d['b4_restrictions'] or 'ok'}")
        if conn:
            print(f"Connectivity: components={conn['component_count']} isolated={len(conn['isolated'])}")
            for c in conn["components"]:
                print(f"  - size {c['size']}: {c['labels']}")
            for w in conn["warnings"]:
                print(f"  warning: {w}")
        if impact:
            print(f"Impact on '{impact['target']}': upstream={impact['upstream_count']} downstream={impact['downstream_count']}")
            if impact["upstream"]:
                print(f"  upstream (depended-on): {impact['upstream']}")
            if impact["downstream"]:
                print(f"  downstream (dependents): {impact['downstream']}")
        print(f"STATUS: {result['status']} (connectivity: {result['connectivity_status']})")
    sys.exit(1 if (hard_fail or strict_fail) else 0)


if __name__ == "__main__":
    main()
