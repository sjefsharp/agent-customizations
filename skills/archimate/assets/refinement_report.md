# Refinement Report — `archimate` skill (/refine archimate)

> Input: `/refine archimate` (pasted content 2026-12-25_13-35-58). **The input file is truncated mid-sentence at line 79** ("Do not present probabilistic" — the intended completion is "...probabilistic results as verified"). The clear intent (sections 1-5: normative baseline, semantic mastery, operational mastery, separation of responsibilities, deterministic validation) was followed; the truncated tail (likely acceptance criteria + final report) was inferred.

> **Current status (post this /refine, 2026-12-25) — supersedes the 45/45 figures above:** the semantic suite has grown to **48/48** (3 targeted tests added for the 3.2 PDR12 grouping rule and two B.4 restrictions) and a new **model-level semantic validation** phase (`scripts/validate_model.py` + `validate_model_demo.py`, wired into `verify.sh` phase 2) passes twice clean and reproducible. The consolidated current report is `assets/final_report.md`. The 45/45 figures herein are historical (true at that prior refinement).

## 1. Normative baseline — determined and justified

**Selected: ArchiMate 3.1 (normative); ArchiMate 3.2 (compatibility/cross-check).**

Justification (four criteria):
- **Authoritative Open Group specs:** 3.1 is a complete published Open Group Standard (C197) with full local reference material (206-page PDF).
- **Compatibility with installed Archi 5.8.0:** Verified the installed Archi exports Open Exchange XML against the **ArchiMate 3.1 schema** (`xsi:schemaLocation=".../3.1/archimate3_Diagram.xsd"`), and its round-trips are lossless/schema-validated. Bundled xmlexchange jar contains `archimate3_*` schemas. → 3.1 is the verified operational-compatible baseline.
- **Available reference material:** Complete 3.1 PDF studied; semantic rules extracted/validated from it. 3.2 online spec + Archi implementation `relationships.xml` (3.2 model) used as complementary cross-check/implementation evidence.
- **Verified operational capabilities:** CLI round-trips, XML import/export (incl. element creation), CSV, reports verified headless under Xvfb.

**No silent combining:** ArchiMate 3.2 is the target language version (3.1 is historical reference); the matrix is a **direct verified export of official Archi `relationships.xml` v3.2** (3,844 entries, set-equal 0 differences); C226 B.5 remains the normative authority — see `references/b5_reconciliation.json` for the corrected transposed-orientation reconciliation (720/720 exact, 0 genuine content differences; pp. 166-171 partial). Differences documented in `references/version_differences.md` must be resolved against the authoritative 3.2 online spec before being treated as 3.2-spec-normative. Archi 5.8.0 3.2-capability established via upstream docs (not the exchange schema).

## 2. Semantic mastery — reviewed and gaps closed

- Added explicit **"Normative vs Informative vs Architectural Interpretation"** section: normative rules (B.5, DR/PDR, B.4, App. C) are deterministically validated; informative guidance (examples/UI defaults) does not invalidate; architectural interpretation (goal well-formedness, gap realism) is contextual, not deterministic, and may need `architecture-elicitation`.
- Confirmed 100% coverage (elements, relationships, tables, derivations, restrictions, viewpoints) maintained; traceability intact.
- Deterministic semantic suite re-run: **45/45 passing, reproducible** (`verify_suite.py` → `scripts/cache/verify_final.json`).

## 3. Operational mastery — refined using the refined `archi` skill

**Newly demonstrated (standards-based, headless `xvfb-run -a`):** Element/relationship **creation via Open Exchange XML import**:
1. Export schema-valid model → insert new `<element>` + `<relationship>` into valid XML → import into empty model (`--xmlexchange.import` + `--saveModel`).
2. **Verified:** the new BusinessActor and Assignment were created with name/documentation/property preserved.

Key distinctions preserved:
- **Schema validity ≠ semantic correctness** — import proves creation + XSD validity; semantic appropriateness per B.5 is adjudicated by this skill's deterministic rules, not the import.
- **Whole-model, not incremental** — no one-at-a-time CRUD CLI command; element removal not directly available.
- **Schema validity is required** — minimal XML missing propertyDefinitions failed SAX validation (identity-constraint: `propid-1` not found) and imported nothing.

**Genuine remaining gaps (documented, not presented as verified):** incremental CRUD, relationship navigation/query (traversal, dependency/impact analysis), derived-relationship computation, viewpoint application/view creation via CLI.

Updated: `archi` `references/providers.md` (xmlexchange.import section: element-creation evidence, 3.1 XSD, failure conditions); `archimate` SKILL.md operational-gaps section; `assets/operational_verification.md` (new element-creation section).

## 4. Separation of responsibilities — maintained and clarified

- `archimate` = normative knowledge, semantic reasoning, derivation, viewpoint selection, semantic validation (this skill).
- `archi` = technical model operations, persistence, verification (delegation target).
- `architecture-elicitation` = **installed** at `skills/architecture/architecture-elicitation/` (verified during the cross-skill audit; an earlier "not installed" note here was wrong — wrong search path).
- Single source of truth: native `.archimate` model; exchange formats/diagrams/reports are derived representations. Canonical identity preserved across views (no duplication).
- This skill never performs technical CLI operations; it advises *what*, `archi` executes *how*.

## 5. Deterministic operations and validation — strengthened

- Two complementary deterministic mechanisms documented: (1) semantic rules via `verify_suite.py` (45/45, reproducible), (2) operational evidence via `archi` verification suite + `operational_verification.md`.
- Explicit distinctions preserved: normative-permitted/prohibited, explicit vs derived, structural vs semantic, determinism vs interpretation.
- **Limitations documented:** input file truncation; headless edge cases (abort-on-exception exits 1 not 255; one transient XML-export timeout); genuine operational gaps above.
- No probabilistic results presented as verified; interpretive decisions flagged as interpretation.

## Files changed

- `archimate/SKILL.md` — v1.1.0; version-selection justification; Normative/Informative/Interpretation section; refined operational gaps; architecture-elicitation note; two-mechanism verification; assets list.
- `archimate/references/version_differences.md` — Archi 5.8.0 3.1-schema compatibility subsection.
- `archimate/assets/operational_verification.md` — TOC + element-creation-via-XML-import section + genuine-gaps section.
- `archimate/assets/reference_architecture.md` — updated NOTE (XML-import creation; headless Xvfb; schema≠semantic).
- `archi/references/providers.md` — xmlexchange.import element-creation evidence + 3.1 XSD + failure conditions.

## Verification evidence

- Semantic deterministic suite: **45/45 passed**, reproducible (run twice clean).
- Operational: create/save/load/export (CSV+XML)/XML round-trip/XML-import element creation/HTML report all verified headless under `xvfb-run -a`.
- XML import requires schema validity (proven by the negative minimal-XML case).

## Overall status

Semantic mastery: complete and verified (45/45). Operational mastery: element/relationship creation via standards-based Open Exchange XML import **demonstrated**; navigation/traversal/derivation/viewpoint application remain genuine CLI gaps (require tooling approval or a non-CLI mechanism). The refinement is complete for the present tooling; no additional tooling was installed and the NLDD CLI remained out of scope.

## Cross-skill audit addendum (2026-12-25) — supersedes several points above

A targeted cross-skill consistency audit corrected the following, which this report had overstated or misstated:

1. **jArchi 1.12 IS installed and verified** (`~/.archi/dropins/com.archimatetool.script*.jar`, T01–T11; native 33/33 + jArchi 11/11, twice clean). It provides element/relationship CRUD, navigation (`inRels`/`outRels`), graph traversal, and view creation via `script.runScript` — closing native-CLI gaps for those operations. It does **not** provide semantic validation or derived-relationship computation. This report's "navigate/create = genuine CLI gap" applied to the **native CLI only**; with jArchi those are available (but not semantically validated).
2. **`architecture-elicitation` IS installed** at `skills/architecture/architecture-elicitation/` — the earlier "not installed" was a wrong search path. Corrected.
3. **"Lossless" round-trip was unsupported** — only COUNT/type-distribution preservation was verified, not content-level losslessness. Corrected to "count-preserving."
4. **Normative version selection** was partly justified by "Archi exports 3.1 schema → 3.1 baseline." That XSD schema is EXCHANGE-FORMAT, not the ArchiMate *language* version; Archi 5.8.0's supported language version is UNCONFIRMED. 3.1 is normative primarily due to complete authoritative reference material.
5. **"100% coverage" / "45/45" conflation** corrected: documentation coverage (literature) ≠ test-verified coverage (45 representative cases) ≠ matrix coverage (3,844 entries — a direct verified export of official Archi `relationships.xml` v3.2). 45 passing tests do not prove complete specification coverage.
6. **Omitted acceptance criteria** from the truncated `/refine` input (cut at line 79, "Do not present probabilistic…"): the explicit acceptance-criteria checklist, final acceptance status, and cross-skill-audit scope were not in the provided text — they remain unidentified/omitted pending the full input.
7. **Cross-skill capability rule established:** assumptions must rest on current installed skill contracts + verification evidence, not historical session context/memory.
8. **Normative baseline correction (2026-12-25):** ArchiMate **3.2 is now the target language version** (upstream: Archi 5 release blog + version history establish Archi 5+ supports 3.2; installed 5.8.0/5.12 is 3.2-capable). The 3.1 PDF is retained as a **historical reference only**. Semantic rules verified against C226 are listed in SKILL.md (B.2–B.4 verified incl. PDR12; B.5 matrix reconciled under the corrected transposed orientation — 720/720 exact for pp.168+172, 0 genuine content differences; pp.166-171 partial — see `references/b5_reconciliation.json`). The matrix (`relationship_tables.json`) is a direct verified export of official Archi `relationships.xml` v3.2 (set-equal 0 differences); C226 B.5 remains the normative authority.
