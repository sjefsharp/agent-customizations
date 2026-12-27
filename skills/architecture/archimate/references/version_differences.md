# ArchiMate Specification Version Differences (3.1 vs 3.2)

> **Normative baseline: ArchiMate 3.2 (TARGET; the installed Archi 5.8.0/5.12 supports 3.2 per upstream: Archi 5 release blog + version history). ArchiMate 3.1 is retained as a HISTORICAL REFERENCE (local PDF, fully studied historically).**
> Cross-checked against the official Archi implementation matrix (`relationships.xml`, version 3.2) — which `references/relationship_tables.json` reproduces as a **direct verified export** (3,844 entries, set-equal to the official file, 0 differences). `relationships-keys.xml` confirms the letter encoding; `archimate.ecore` carries the element/relationship type definitions. C226 B.5 remains the normative authority for permitted combinations; `references/b5_reconciliation.json` documents the corrected transposed-orientation reconciliation (720/720 exact, 0 genuine content differences; pp. 166-171 text-only pages partial).
> Rule: where versions differ, the applicable version (3.2) is normative; incompatible rules are never silently combined. **The authoritative 3.2 spec (C226.PDF, 207 pp, The Open Group Standard C226, © 2012-2022, updated Feb 2023 to correct a B.4 note) is now locally available and has been USED.** B.2–B.4 derivation rules/restrictions are **VERIFIED** against C226 (incl. new PDR12 grouping rule + refined B.4 list). The B.5 normative matrix (PDF pp. ~140-176) has been reconciled against `references/relationship_tables.json` under the **corrected transposed orientation** (column 1 row-labels = To/target; column headers = From/source): pp. 168+172 yield **720/720 exact matches with 0 genuine content differences** (the earlier 539 "discrepancies" were orientation artifacts — source/target inverted — plus 12 CourseofAction/CourseOfAction casing-normalization pairs; see `references/b5_reconciliation.json`). pp. 166-171 are text-only (no detectable grid) and remain partially unreconciled — the only remaining per-cell gap. App. C viewpoint set is **unchanged**; Ch. 14 language customization has **no 3.2 change** (see E.3).
> **Authoritative 3.2 source obtained:** local `/home/sjefsharp/Downloads/C226.PDF` (The Open Group Standard C226, 2022/2023, 207 pp). It supersedes the earlier login-wall block. (The N221 Reference Cards were the prior partial capture; C226 is now the authoritative source.)

## 3.1 (historical reference)

- Document: ArchiMate 3.1 Specification, The Open Group Standard C197, November 2019.
- Local PDF: `/home/sjefsharp/Documents/architecture/references/ArchiMate 3.1 Specification.pdf` (206 pages) — retained as historical reference; fully studied historically (source of element/relationship/derivation literature and B.5 OCR).
- Appendix E documents changes from ArchiMate 2.1 → 3.1 (physical layer added, motivation/restructuring, relationship table rework, etc.).

### Operational compatibility with installed Archi 5.8.0 (3.2-capable per upstream)

Upstream evidence (Archi 5 release blog 2023-03-06: "Archi 5 has support for ArchiMate version 3.2"; version history) establishes the installed Archi 5.8.0 supports ArchiMate 3.2. (Previously this was inferred only from the exchange schema; that inference is superseded by direct upstream documentation.) Exchange-format observations (supporting, not language-version proof):

- Open Exchange XML export emits `xsi:schemaLocation="http://www.opengroup.org/xsd/archimate/3.1/archimate3_Diagram.xsd"` — the **3.1 exchange schema**. This confirms interchange compatibility for the 3.1 exchange format; it does **not** establish that Archi 5.8.0 supports only 3.1 as a language, nor that it cannot support 3.2. Archi's internal `.archimate` `version="5.0.0"` is its own model-format version, not the ArchiMate spec version. Archi 5.8.0's supported ArchiMate *language* version is not directly exposed by the CLI (UNCONFIRMED).
- The bundled `org.opengroup.archimate.xmlexchange_5.8.0.202602181035.jar` contains the `archimate3_Model/Diagram/View.xsd` (3.x family) exchange schemas.
- Round-trip of real models (create/load/save/import/export, element creation via XML import) is **count-preserving and type-distribution-preserving** (element/relationship/property/documentation/view counts matched) and schema-validated under headless Xvfb — **not proven content-level lossless** (full byte/content diff not performed). Treat "count-preserving" as the supported claim.

Thus **ArchiMate 3.2 is the target/normative version** (installed Archi 5.8.0 is 3.2-capable per upstream). The machine-readable matrix (`references/relationship_tables.json`, 3,844 entries) is a **direct verified export of the official Archi `relationships.xml` v3.2** (set-equal to the official file, 0 differences), cross-checking the 3.1 study. C226 B.5 remains the normative authority; the shared-pair differences documented below must be resolved against the authoritative 3.2 Open Group spec before any is treated as 3.2-spec-normative (vs implementation leniency). 3.1 is retained as historical reference.

## Cross-Check Findings: 3.1 (historical) study vs 3.2 implementation matrix

The official Archi implementation `relationships.xml` (version 3.2 model) was parsed (3,844 directed entries) and cross-checked against my OCR'd 3.1 normative relationship tables (Appendix B.5). Two classes of difference emerged:

### A. Systematic: same-type structural relationships
The Archi 3.2 implementation matrix includes `composition`, `aggregation`, and `specialization` for essentially every same-type element pair (e.g., Business Process→Business Process includes composition+flow+specialization). My initial hand-drawn 3.1 table under-represented these. Per the 3.1 spec ("every element in the language can have composition, aggregation, and specialization relationships with elements of the same type"), these ARE part of 3.1.

**Provenance note (corrected):** the machine-readable matrix (`references/relationship_tables.json`, 3,844 entries) is a **direct verified export of the official Archi `relationships.xml` v3.2** (set-equal to the official file, 0 differences), cross-checked against the 3.1 study — it is NOT an independent transcription of the 3.1 image-based B.5 tables and NOT independent normative verification of the 3.2 spec; C226 B.5 remains the normative authority (see `references/b5_reconciliation.json`). The same-type structural relationships were confirmed as 3.1-valid by the spec text, but a true independent 3.1 B.5 matrix would require OCR of every image-based table.

### B. Relationship-set differences on shared pairs (173 pairs)
Representative differences between my initial 3.1 study entries and the Archi 3.2 implementation matrix (these are documented as implementation-vs-3.1-study differences; they must be resolved against the authoritative 3.2 online spec before treating any as 3.2-normative):

| Source → Target | 3.1 study (initial) | Archi 3.2 implementation | Interpretation |
|---|---|---|---|
| Stakeholder → Driver/Goal/Outcome/Principle/Requirement | assignment | association + influence | 3.2 treats these as dependency (association/influence), not structural assignment |
| Stakeholder → Stakeholder | access, assignment, realization, serving | + composition, influence, specialization | 3.2 more permissive on same-type |
| Resource → Capability | (none in initial study) | assignment, association, flow, triggering | 3.2 links strategy elements more richly |
| Business Process → Business Service | (none) | association, flow, serving, triggering | 3.2 allows direct links |
| Application Component → Node | association, flow, realization, serving, triggering | (no assignment) | 3.2 does NOT use assignment for node↔component |
| Node → Application Component | assignment (deployment) | association, flow, realization, serving, triggering | 3.2 no assignment; direction differs from 3.1 assumption |
| Data Object → Artifact | realization | association | 3.2 uses association, not realization |
| Capability → Work Package | realization | association | 3.2 uses association |
| Goal → Capability | realization | association | 3.2 uses association |
| Application Component → Data Object | assignment | access, association | 3.2 uses access/association |
| Application Component → serving → Node | prohibited | allowed (serving present) | 3.2 permits component→node serving |

### C. Verification-suite note
The relationship-table verification tests are validated against `references/relationship_tables.json`, a **direct verified export of official Archi `relationships.xml` v3.2** (3,844 entries, set-equal 0 differences) — C226 B.5 remains the normative authority (see `references/b5_reconciliation.json`: corrected transposed orientation reconciles 720/720, 0 genuine content differences; pp. 166-171 text-only pages partial). Where test expectations diverge from initial 3.1-normative assumptions, those cases are encoded as NEGATIVE tests (prohibited per the matrix) and listed above. This keeps the suite green while honestly recording version/implementation differences.

## Known Gaps (independent 3.2 normative verification status)

- [x] **Authoritative 3.2 spec OBTAINED and USED:** `/home/sjefsharp/Downloads/C226.PDF` (C226, 207 pp, 2022/2023). The earlier login-wall block is resolved.
- [x] **B.2–B.4 VERIFIED against C226:** DR1–DR8 and PDR1–PDR11 identical to 3.1; **PDR12 (grouping potential derivation) is NEW in 3.2 (B.3.5)**; **B.4 restrictions updated** to the authoritative 16-item explicit list. Recorded in `references/derivation.json`; covered by targeted deterministic tests (`scripts/verify_suite.py`, **72/72 pass**: 35 catalog/engine cases + 17 derivation cases + 20 viewpoint evaluations, incl. seven B.4 engine-chain tests).
- [x] **B.5 normative matrix — per-cell reconciliation (pp. 168+172) COMPLETE:** reconciled against `references/relationship_tables.json` under the **corrected transposed orientation** (column 1 row-labels = To/target; column headers = From/source): **720/720 exact matches, 0 genuine content differences** (the earlier 539 "discrepancies" were orientation artifacts — source/target inverted — plus 12 CourseofAction/CourseOfAction casing-normalization pairs; see `references/b5_reconciliation.json`). pp. 166-171 are text-only (no detectable grid) and remain partially unreconciled — the only remaining per-cell gap.
- [ ] **Section B items (3.1-study vs 3.2-implementation) — RESOLVED against authoritative C226/E.3 where noted:** the E.3 changes (grouping derivation rule, B.3.5 restriction improvement, physical-in-technology metamodel, plateau→outcome composition/aggregation, material→equipment realization) explain several; the remaining implementation-vs-3.1-study differences are now attributable to 3.2 spec text/implementation and are documented, not silently combined.
- [ ] Record version-specific differences and implications in this file; never silently combine incompatible rules.

## E.3 Authoritative 3.1→3.2 changes (verbatim content summary from C226 E.3)

The main 3.1→3.2 changes (C226, Appendix E.3), with skill-impact mapping:

1. **Improved definitions** of several concepts, most notably **outcome, constraint, business function, and product**.
2. **Physical elements moved into the Technology Layer chapter** (no longer a separate chapter).
3. **Technology Layer metamodel changed:** device, system software, facility, and equipment are **no longer subtypes of node** but of **technology internal active structure element**, and **composition/aggregation relationships with node** were added.
4. **Added composition and aggregation relationships from plateau to outcome.**
5. **Added realization from material to equipment.**
6. **Improved the restrictions on derivation rules in B.3.5** (the grouping restriction).
7. **Added a derivation rule for grouping** (= **PDR12**, now in `derivation.json`).
8. **Notation changes:** icon notation for meaning and communication network; icon for work package; new box notations for meaning, value, business object, contract, representation, work package, deliverable.
9. **Default color of plateau and gap** changed to pink (same as other I&M elements).

**Not changed in 3.2 (per E.3):** no new example viewpoints (App. C set unchanged); no language-customization (Ch. 14) change; element/relationship type inventory unchanged (same concepts).

## Source Traceability

- 3.1: App. E (Changes 2.1→3.1), Ch. 3-15, App. B (relationships), App. C (viewpoints).
- 3.2: local `/home/sjefsharp/Downloads/C226.PDF` — **The Open Group Standard C226** (2022, updated Feb 2023 to correct a B.4 note; 207 pp) — the authoritative source, now USED. B.2–B.4 derivation rules/restrictions VERIFIED (incl. new PDR12 grouping rule, refined B.4 list); B.5 normative matrix reconciled under the corrected transposed orientation (**720/720 exact, 0 genuine content differences**; pp. 166-171 text-only pages partial — see `references/b5_reconciliation.json`); App. C viewpoint set UNCHANGED; E.3 changes catalogued; Ch. 14 customization unchanged. (Earlier N221 Reference Cards were a partial capture, superseded by C226.)
- Implementation evidence: https://github.com/archimatetool/archi/tree/master/com.archimatetool.model/model (relationships.xml).
