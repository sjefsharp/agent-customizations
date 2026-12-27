#!/usr/bin/env python3
"""Deterministic matrix generation/verification procedure.

Regenerates references/relationship_tables.json from the PINNED official Archi
artifact and verifies it equals the canonical file, proving reproducibility.

Pinned source (immutable): Archi release_5.8.0 commit ee6508693dc3
  -> https://raw.githubusercontent.com/archimatetool/archi/ee6508693dc3/com.archimatetool.model/model/relationships.xml

Procedure (deterministic):
  1. Fetch relationships.xml from the pinned commit SHA (immutable).
  2. Parse <source concept=S><target concept=T relations="R"/></source> entries.
  3. Emit each as {source, target, relations_raw=R.lower(),
     relationships=sorted(full names of R letters), source_spec="official_relationships_xml_3.2"}.
     Letter->full: a=access c=composition f=flow g=aggregation i=assignment
     n=influence o=association r=realization s=specialization t=triggering v=serving.
  4. Sort by (source, target).
  5. Compare SET-EQUAL (source,target,relations_raw,relationships) with the canonical
     references/relationship_tables.json; report sha256 of the allowed_relationships slice.

Usage:
  python3 scripts/generate_relationship_matrix.py            # fetch pinned source & verify
  python3 scripts/generate_relationship_matrix.py --source /path/to/relationships.xml   # use local file
Exit 0 = reproducible/set-equal; 1 = mismatch.
"""
import argparse, hashlib, json, sys, urllib.request
import xml.etree.ElementTree as ET

COMMIT = "ee6508693dc3"                      # Archi release_5.8.0 immutable commit
MODEL_PATH = "com.archimatetool.model/model/relationships.xml"
PINNED_URL = f"https://raw.githubusercontent.com/archimatetool/archi/{COMMIT}/{MODEL_PATH}"
CANONICAL = "references/relationship_tables.json"
LETTER_FULL = {"a":"access","c":"composition","f":"flow","g":"aggregation","i":"assignment",
               "n":"influence","o":"association","r":"realization","s":"specialization",
               "t":"triggering","v":"serving"}

def build_entries(xml_bytes):
    root = ET.fromstring(xml_bytes)
    entries = []
    for s in root.findall("source"):
        for t in s.findall("target"):
            raw = (t.get("relations") or "").lower()
            entries.append({
                "source": s.get("concept"),
                "target": t.get("concept"),
                "relationships": sorted(LETTER_FULL[c] for c in raw),
                "relations_raw": raw,
                "source_spec": "official_relationships_xml_3.2",
            })
    entries.sort(key=lambda e: (e["source"], e["target"]))
    return entries

def sha256(b):
    return hashlib.sha256(b).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", help="local path to relationships.xml (skip fetch)")
    ap.add_argument("--canonical", default=CANONICAL)
    args = ap.parse_args()

    if args.source:
        xml_bytes = open(args.source, "rb").read()
        print(f"Source (local): {args.source}  sha256={sha256(xml_bytes)}")
    else:
        print(f"Fetching PINNED source (commit {COMMIT}): {PINNED_URL}")
        xml_bytes = urllib.request.urlopen(PINNED_URL, timeout=60).read()
        print(f"Source sha256={sha256(xml_bytes)}  bytes={len(xml_bytes)}")

    entries = build_entries(xml_bytes)
    canonical = json.load(open(args.canonical))
    cur = {(e["source"], e["target"]): (e["relations_raw"], tuple(e["relationships"])) for e in canonical["allowed_relationships"]}
    new = {(e["source"], e["target"]): (e["relations_raw"], tuple(e["relationships"])) for e in entries}
    set_equal = cur == new

    print(f"\nCanonical entries: {len(cur)} | regenerated: {len(new)}")
    print(f"SET-EQUAL (source,target,relations_raw,relationships): {set_equal}")
    print(f"sha256(regenerated allowed_relationships): {sha256(json.dumps(entries, sort_keys=True).encode())}")
    print(f"sha256(canonical    allowed_relationships): {sha256(json.dumps(canonical['allowed_relationships'], sort_keys=True).encode())}")
    print(f"\nREPRODUCIBLE and SET-EQUAL: {set_equal}")
    sys.exit(0 if set_equal else 1)

if __name__ == "__main__":
    main()
