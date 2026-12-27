---
name: archimate
description: ArchiMate semantics, derivation, viewpoints and validation.
version: "1.3.2"
author: Hermes Agent (architect profile)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [archimate, architecture, modeling, semantics]
    related_skills: [archi, architecture-elicitation]
---

> **Normative baseline correction (2026-12-25):** Official upstream evidence confirms Archi supports ArchiMate 3.2 since v5.0 (Archi 5 release blog, 2023-03-06: "Archi 5 has support for ArchiMate version 3.2"; version history). **ArchiMate 3.2 is now the target language version.** The ArchiMate 3.1 PDF is retained as a **historical reference** only. The authoritative 3.2 spec (**C226.PDF**, 207 pp, locally at `/home/sjefsharp/Downloads/C226.PDF`) has now been **USED**: **B.2–B.4 derivation rules/restrictions are VERIFIED** (incl. new **PDR12** grouping rule + refined B.4 list); the **B.5 normative matrix** located (pp ~140-176): **720 normative pairs from pp. 168+172 extracted via PyMuPDF `page.find_tables()` and reconciled** (720/720 exact under the CORRECT (transposed) orientation with 0 genuine content differences; the original 539 'discrepancies' were orientation artifacts (source/target inverted) + 12 CourseofAction/CourseOfAction casing pairs — falsification CONFIRMED the matrix is transposed (col1=To/target, cols2-7=From/source)); pp. 166-171 text-only remain partially unreconciled. `relationship_tables.json` regenerated as a **direct verified export of official Archi `relationships.xml` v3.2** (3,844 entries, set-equal 0 differences). App. C viewpoint set **unchanged**; E.3 changes catalogued; Ch. 14 customization unchanged. Semantic rules not yet independently verified are explicitly listed in [Version-selection justification](#version-selection-justification). The machine-readable matrix is a direct export of the official implementation artifact and is **NOT independent normative verification of every B.5 cell**.
> **Cross-skill audit status (2026-12-25):** Reconciled with installed Archi 5.8.0 and jArchi 1.12.0 (both installed/verified). `architecture-elicitation` IS installed at `skills/architecture/architecture-elicitation/`; jArchi 1.12 closes native-CLI CRUD/navigation/view gaps (but not semantic validation/derivation); round-trip is count-preserving, not proven lossless; XSD schema ≠ ArchiMate language version; coverage tiered (**72 tests** = representative subset). See `assets/refinement_report.md` and `assets/operational_verification.md`.
# `archimate` — ArchiMate Language & Architectural Reasoning Skill

> Single source of truth for ArchiMate semantics. Use this skill to select, justify, derive, and validate architecture model content. Delegate *technical* model operations (create/load/save/import/export via the official Archi CLI) to the `archi` skill.

## Table of Contents

- [When to Use](#when-to-use)
- [Responsibility Split: `archimate` vs `archi`](#responsibility-split-archimate--architecture-elicitation--archi)
- [Specification Basis & Coverage](#specification-basis--coverage)
- [Normative vs Informative vs Architectural Interpretation](#normative-vs-informative-vs-architectural-interpretation)
- [Language Foundations & Generic Metamodel](#language-foundations--generic-metamodel)
- [Layers & Aspects](#layers--aspects)
- [Element Semantics & Selection Guidance](#element-semantics--selection-guidance)
- [Relationship Semantics & Normative Tables](#relationship-semantics--normative-tables)
- [Relationship Derivation Rules & Restrictions](#relationship-derivation-rules--restrictions)
- [Viewpoint Catalogue & Selection Guidance](#viewpoint-catalogue--selection-guidance)
- [Canonical Model Integrity & Navigation](#canonical-model-integrity--navigation)
- [Modelling Patterns & Anti-Patterns](#modelling-patterns--anti-patterns)
- [Semantic Validation](#semantic-validation)
- [Architectural Coherence Review Protocol](#architectural-coherence-review-protocol)
- [Practical Examples (Reference Architecture)](#practical-examples-reference-architecture)
- [Specification Version Differences (3.1 vs 3.2)](#specification-version-differences-31-vs-32)
- [Operational Capability Gaps](#operational-capability-gaps)
- [Verification Suite](#verification-suite)
- [Source Traceability](#source-traceability)

---

## When to Use

Activate this skill when the task involves any of:

- Choosing or justifying an ArchiMate element or relationship type by architectural meaning.
- Determining whether a direct relationship between two element types is permitted or prohibited.
- Deriving (valid / potential / prohibited) an indirect relationship from a chain of modelled relationships.
- Selecting or applying an official example viewpoint for a stakeholder concern.
- Assessing cross-layer coherence and traceability (motivation → strategy → business → application → technology → physical → implementation & migration).
- Detecting semantic errors, duplicate canonical elements, or traceability gaps that a tool may silently accept.
- Evaluating a modelling decision against the normative ArchiMate specification rather than tool behaviour.

Do NOT activate this skill for pure Archi application operation (launching the GUI, running a CLI command, importing/exporting `.archimate` files). Those belong to `archi`.

**Load order (progressive disclosure):** start here; element/selection semantics → `references/elements.md`, `references/relationships.md`; derivation → `references/derivation.json` (+ `references/spec-verification.md` to re-verify against an authoritative PDF); viewpoints → `references/viewpoints.md`; coherence review → `references/architectural-coherence.md`; 3.1-vs-3.2 history → `references/version_differences.md`; verified operational evidence and host paths → the `archi` skill and `assets/operational_verification.md`.

## Responsibility Split: `archimate` / `architecture-elicitation` / `archi`

| Concern | `archimate` (this skill) | `architecture-elicitation` | `archi` (existing skill) |
|---|---|---|---|
| Stakeholder intent, evidence, elicitation completeness, approval | advises on meaning only | ✅ | ❌ |
| Element/relationship semantics, selection, justification | ✅ | ❌ | ❌ |
| Relationship derivation (valid/potential/prohibited) | ✅ | ❌ | ❌ |
| Viewpoint selection & catalogue | ✅ | ❌ | ❌ |
| Semantic validity, architectural coherence, relationship meaning | ✅ | ❌ | ❌ |
| Cross-layer traceability & impact reasoning | ✅ | ❌ | ❌ |
| Technical model operations (CLI/jArchi), persistence, realization fidelity | ❌ | ❌ | ✅ |
| CSV / Open Exchange XML import/export | ❌ | ❌ | ✅ |
| HTML / Jasper reporting | ❌ | ❌ | ✅ |

`archimate` never performs technical model operations. `archi` never makes semantic decisions. When a semantic conclusion must be persisted into a model, `archimate` advises *what* to create and `archi` executes *how*.

## Specification Basis & Coverage

**Normative authority going forward: ArchiMate 3.2 Specification** (The Open Group Standard, Document C226, November 2019, updated Feb 2023 to correct a B.4 note; 207 pp), local PDF:

`/home/sjefsharp/Downloads/C226.PDF`

**Historical reference only: ArchiMate 3.1 Specification** (The Open Group Standard, Document C197, November 2019), local PDF:

`/home/sjefsharp/Documents/architecture/references/ArchiMate 3.1 Specification.pdf`

(206 pages; text extracted for study at the profile scratch dir. Fully studied historically; retained only for the element/relationship/derivation literature and the B.5 OCR work. Never combined with 3.2 rules.)

### Version-selection justification

**Target language version: ArchiMate 3.2.** Upstream evidence: the Archi 5 release blog (2023-03-06) states "Archi 5 has support for ArchiMate version 3.2"; the Archi version history confirms the 5.x lineage (installed 5.8.0, Feb 2026; current 5.12, Nov 2026). Archi 5.x even notes "Improvements to ArchiMate relationship rules" and "derived and direct relationships" handling (5.10). **The installed Archi 5.8.0 therefore supports ArchiMate 3.2** — unlike the earlier position, this is now established by direct upstream documentation, not inferred from an exchange schema.

**The ArchiMate 3.1 PDF is retained as a historical reference only** (the 206-page local PDF, fully studied, still the source of the element/relationship/derivation literature and the B.5 OCR work).

**Semantic rules verified against the authoritative ArchiMate 3.2 specification** (C226.PDF, local `/home/sjefsharp/Downloads/C226.PDF`): **B.2–B.4 are VERIFIED** — DR1–DR8 and PDR1–PDR11 are identical to 3.1; **PDR12 (grouping potential derivation) is NEW in 3.2 (B.3.5)**; and the **B.4 restrictions** are the authoritative 16-item explicit list (recorded in `references/derivation.json`). The production engine is behaviorally tested for DR2/PDR12 (`verify_production.py`) and for B.4 restrictions R1–R6 via six real 2-step chains plus an opposing DR4/R15 chain (`verify_suite.py`); the full catalog is encoded and verify_suite.py passes **72/72** (35 catalog/engine cases + 17 derivation cases + 20 viewpoint evaluations). This is a catalog plus targeted-engine subset, not independent normative verification of every B.5 cell. The following remain limited / not fully independently verified:

- The authoritative **3.2 B.5 relationship tables** (matrix located pp ~140-176 in C226.PDF). Grid-detectable pages (e.g., 168 Business to-columns 63×8, 172 Technology to-columns 63×8, 175 Other/Grouping 11×6) are extractable via PyMuPDF `page.find_tables()` (clean cell grids); pp. 166-171 are text-only (no detectable grid — `page.find_tables()` returns empty even though matrix text is present; cell-column alignment is ambiguous, so they remain partially unreconciled). **720 normative from→to pairs from pp. 168+172 were extracted via `page.find_tables()` and reconciled against the implementation matrix** (CORRECT transposed orientation (col1=To/target, cols2-7=From/source): the 720 pairs reconcile **720/720 (100%)** with **0 genuine content differences**; the original inverted orientation gave 181 exact/539 mismatch (superseded). The 539 were **semantic cell-mapping (orientation) artifacts + 12 CourseofAction/CourseOfAction casing-normalization pairs** — character extraction was correct (21/21), the error was source/target inversion, not content. Full results: `references/b5_reconciliation.json`. pp. 166-171 remain text-only/unreconciled (coverage gap unchanged).
- **Provenance of `references/relationship_tables.json`:** regenerated as a **direct verified export of the official Archi artifact `relationships.xml` (version="3.2**) at `com.archimatetool.model/model` (https://github.com/archimatetool/archi/tree/master/com.archimatetool.model/model). Provenance confirmed: official file declares `version="3.2"`, contains exactly 3,844 `<source>/<target relations="…">` entries, and is **set-equal to this file's entries (3,844, 0 differences)** — so this file is now a direct reuse of the official artifact, not an independent reconstruction. `relationships-keys.xml` confirms the 11-letter encoding (a=Access … v=Serving); `archimate.ecore` carries the element/relationship type definitions; `viewpoints.xml` carries the 25 official viewpoints (declares version 3.0, still valid baseline in Archi 5.8). Compatibility: Archi 5.8.0 is 3.2-capable per upstream (Archi 5 release blog + version history); operational capabilities verified headless (`xvfb-run -a`), native CLI providers + jArchi 11/11 all pass twice clean.

**Coverage status — tiered and precise (NOT a single "100% verified" claim):**
- **Documentation coverage (of the specification):** 3.1 chapters/appendices reviewed historically; the 3.2 online spec is the target and its authoritative B.5/B.2–B.4/App. C text is **not yet fully studied** (Known Gap in `version_differences.md`). Element/relationship types, normative tables, derivation rules, restrictions, and viewpoints are *documented* in `references/`.
- **Test-verified coverage (deterministic suite):** `scripts/verify_suite.py` passes **72/72 representative cases** (35 catalog/engine cases + 17 derivation cases + 20 viewpoint evaluations) — permitted/prohibited combinations, derivations (valid/potential/prohibited), B.4 restrictions R1–R6 via real 2-step engine chains plus an opposing DR4/R15 chain, and the complete Appendix C viewpoint catalogue. A *representative subset*, not exhaustive.
- **Matrix coverage:** `references/relationship_tables.json` contains **3,844 allowed-combination entries — a direct verified export of official Archi `relationships.xml` v3.2** (`relationships-keys.xml` confirms the letter encoding; `archimate.ecore` the type definitions), **set-equal to the official file (0 differences)**. **This is the official implementation matrix (not an independent reconstruction) and is NOT independent normative verification of the 3.2 spec** — C226 B.5 remains the normative authority; see `b5_reconciliation.json` — corrected transposed orientation reconciles 720/720 with 0 genuine content differences (original 539 were orientation artifacts + 12 casing-normalization pairs). **Pinning:** sourced from the immutable Archi `release_5.8.0` commit ee6508693dc3; `references/relationship_tables.json` records the pinned URL, commit SHA, sha256 artifact checksums, and `scripts/generate_relationship_matrix.py` regenerates/verifies deterministically against the pinned source (exit 0 iff reproducible+set-equal; 3844 entries, 0 differences vs the pinned 5.8.0 source).
- **Explicit caveat:** 72 passing tests do **not** prove complete specification coverage, and the implementation matrix is **not** independent normative verification of 3.2. Do not equate a passing suite or the matrix with normative completeness. Formal rules remain traceable to spec sections.

**Copyright:** No copyrighted specification text is reproduced in full. Only extracted knowledge organized for reasoning, with section-level traceability.

**Reading the normative relationship tables (B.5):** Appendix B.5 tables are graphical or misaligned text. **Prefer PyMuPDF `page.find_tables()` on grid-detectable pages** (e.g., C226 pp. 168 Business, 172 Technology, 175 Other/Grouping); it returns clean cell grids. `pdftotext` may return **nothing** (image-only pages) or misaligned text whose letters (r/R, N/n, O/o) and cell-column positions do not reliably map to from→to pairs; plain-text extraction alone is not trustworthy for per-cell values. **Verify orientation before trusting any cell mapping:** column 1 row-labels = To/target; header row = From/source (the matrix is transposed relative to a naive reading — the header `From → ↓ To` means From is horizontal/columns and To is vertical/rows). Confirm with a known relationship: `BusinessRole → BusinessProcess` (active structure → behavior) cell at row=BusinessProcess, column=BusinessRole should contain `i` (assignment). If it does not, the orientation is inverted — always verify empirically by comparing both orientations against the implementation matrix; the orientation with near-100% match is correct. If pages are text-only with no detectable grid, fall back to rendering pages to PNG (`pdftoppm`) and tesseract OCR, then validate column alignment + letter decoding. If extraction remains unreliable, document the limitation and retain the implementation-derived matrix rather than corrupting it with guessed cells. Match element names case-insensitively (e.g., normative `CourseofAction` vs implementation `CourseOfAction`).

## Normative vs Informative vs Architectural Interpretation

The skill explicitly separates three categories, because conflating them is a common modelling error:

- **Normative rules** — binding constraints derived from the specification: metamodel, permitted/prohibited element combinations (B.5), derivation rules DR1-DR8/PDR1-PD11 (B.2-B.3), restrictions (B.4), viewpoint catalogue (App. C). A model violating these is **invalid**; the verification suite (`verify_suite.py`) tests these deterministically.
- **Informative guidance** — specification examples, recommended practices, notation illustrations, and implementation-specific behavior (e.g., Archi's UI defaults, report templates). These guide but do not invalidate; a model may legitimately differ from an example.
- **Architectural interpretation** — contextual judgement that the specification does not determine: whether a goal is well-formed, whether a capability gap is realistic, whether a modelling choice fits stakeholder intent. These require domain/stakeholder reasoning (and, where human input is needed, the `architecture-elicitation` skill) and are **not** deterministically verifiable.

Deterministic validation (`verify_suite.py`) is applied only to normative rules. Interpretive decisions are flagged as interpretation, not as verified results.

## Language Foundations & Generic Metamodel

ArchiMate is a lightweight, coherent Enterprise Architecture modelling language. Design principles: separation of concerns (layers/aspects), active/passive structure vs behaviour, internal/external structure, and abstraction levels.

- **Core Framework:** Business, Application, Technology layers (+ Motivation, Strategy, Implementation & Migration aspects).
- **Full Framework:** adds the Physical layer.
- **Elements** carry identity, name, documentation, and properties. One architectural concept = one canonical model identity (see [Canonical Model Integrity](#canonical-model-integrity--navigation)).
- **Generic metamodel:** elements relate via structural, dependency, dynamic, and other relationships; composition/aggregation/specialization apply within the same element type.
- **Language customization:** profiling (Section 15.1) adds attributes; specialization (Section 15.2) derives new concepts from existing ones, inheriting allowed relationships. Specialization is informative example territory — the core language is normative.

## Layers & Aspects

| Aspect / Layer | Purpose | Abstraction | Key element kinds |
|---|---|---|---|
| Motivation | intent, direction, outcomes, boundaries | high | Stakeholder, Driver, Goal, Outcome, Principle, Requirement, Constraint, Meaning, Value, Assessment |
| Strategy | translate motivation into strategic direction | high | Resource, Capability, Value stream, Course of action |
| Business | organisational responsibility & value delivery | mid | Business actor/role/collaboration, process/function/interaction/service/event, object, contract, representation, product |
| Application | application services, interfaces, data | mid | Application component/collaboration, function/interaction/process/service, interface, data object, artifact |
| Technology | infrastructure & execution environment | low | Node, device, system software, network, path, technology service/process/function/interaction/event, artifact, communication network, distribution network |
| Physical | equipment, facilities, materials, distribution | low | Equipment, facility, material, distribution network, path, node/device (physical) |
| Implementation & Migration | programmes, projects, plateaus, gaps, transitions | time-based | Work package, deliverable, implementation event, plateau, gap |

Cross-layer coherence: motivation/strategy guide lower layers; implementation & migration support realisation. Higher-level concepts do *not* uniquely determine lower-level architecture; lower-level findings may expose gaps in higher-level assumptions.

## Element Semantics & Selection Guidance

Select elements by *meaning*, not by shape. Key distinctions:

- **Actor vs Role vs Collaboration:** actor = entity capable of behaviour; role = responsibility; collaboration = aggregate of roles.
- **Process vs Function vs Service:** process = flow of events; function = internal behaviour; service = exposed behaviour with interface.
- **Behavior vs Structure:** behavior elements (process, function, service, event, interaction) are triggered/access; structure elements (component, actor, node, device) are assigned/composed/aggregated.
- **Passive structure:** data object, artifact, object, contract, representation, product, material — accessed by behavior, realized by structure/technology.
- **Motivation vs Strategy:** goal/outcome/principle/requirement = intent; capability/resource/value-stream/course-of-action = how to achieve it.
- **Implementation & Migration:** work package/deliverable = planned work/result; plateau = stable state; gap = difference between plateaus; implementation event = instantaneous state change.

**When to specialize vs. use native:** prefer native concepts; specialize (Section 15.2) only when a domain concept has no native equivalent, documenting the parent concept and inheritance. Mission/vision are not native ArchiMate elements — model them as a specialized Driver/Goal or justify the specialization.

## Relationship Semantics & Normative Tables

Every relationship has: definition, direction (source→target), permitted element combinations, restrictions, and intra-/cross-layer usage. **Syntactic validity ≠ semantic appropriateness.** A permitted relationship is not necessarily the right one for a given situation.

Relationship types (letter codes per spec B.5):
access(a), composition(c), flow(f), aggregation(g), assignment(i), influence(n), association(o), realization(r), specialization(s), triggering(t), serving(v).

**Structural:** assignment, aggregation, composition, realization, specialization.
**Dependency:** serving, access, influence, association.
**Dynamic:** flow, triggering.
**Other:** (grouping/location relationships per B.6).

The complete normative allowed-combination matrix is in `references/relationship_tables.json` — a **direct verified export of the official Archi artifact `relationships.xml` (version="3.2**) at `com.archimatetool.model/model` (3,844 entries, set-equal to the official file, 0 differences), `relationships-keys.xml` confirming the letter encoding, `archimate.ecore` carrying the element/relationship type definitions. Key cross-layer rules (Ch. 12): business→application/technology serving/realization; application→technology serving/realization; derived cross-layer relationships via B.2-B.3 chains. C226 B.5 is the normative authority for permitted combinations; `b5_reconciliation.json` documents the reconciliation: under the corrected transposed orientation 720/720 exact, 0 genuine content differences (the original 539 were orientation artifacts + 12 casing-normalization pairs; falsification confirmed transposition).

## Relationship Derivation Rules & Restrictions

**Valid derivations (certain):** DR1 specialization transitivity; DR2 structural chaining (weakest wins; realization<assignment<aggregation<composition); DR3/DR4 structural↔dependency; DR5-7 structural↔dynamic; DR8 triggering transitivity.

**Potential derivations (uncertain, modeler decides):** PDR1-4 specialization with other relationships; PDR5-6 structural↔dependency; PDR7 dependency chaining (weakest: association<influence<access<serving); PDR8-10 structural↔dynamic & flow chaining; PDR11 triggering↔structural.

**Restrictions (B.4):** domains = Motivation, Strategy, Core (Business/Application/Technology/Physical/Location), Implementation & Migration. E.g., I&M/core/strategy→motivation: only realization/influence, nothing back; I&M/core→strategy: only realization, nothing back; I&M→core: only realization, nothing back; access derivations only target passive structure; passive-structure source only realization/influence; no derivation through a distinct third domain; grouping exemptions; location = core.

Full machine-readable rules: `references/derivation.json`. Trace each derived relationship to its source relationships, elements, and rule (DR/PDR number, B.2/B.3).

## Viewpoint Catalogue & Selection Guidance

A viewpoint = subset of elements/relationships + representation, governed per ISO/IEC 42010 (Ch. 14). Purpose dimensions: Designing/Deciding/Informing. Content dimensions: Details/Coherence/Overview.

**Complete official example viewpoint catalogue (spec Appendix C):**

*Basic (13):* Organization, Application Structure, Information Structure, Technology, Layered, Physical, Product, Application Usage, Technology Usage, Business Process Cooperation, Application Cooperation, Service Realization, Implementation and Deployment.

*Motivation (4):* Stakeholder, Goal Realization, Requirements Realization, Motivation.

*Strategy (5):* Resource, Capability, Value Stream, Course of Action, Outcome Realization.

*Implementation & Migration (3): Project, Migration, Implementation and Migration.

Select by stakeholder concern & architectural question. Combine viewpoints for complementary concerns on ONE underlying model — never duplicate canonical elements for another view (see [Canonical Model Integrity](#canonical-model-integrity--navigation)). Full catalogue with stakeholders/concerns/elements/scope: `references/viewpoints.md`.

## Canonical Model Integrity & Navigation

- One architectural concept = one canonical model identity, reused across all views.
- Distinguish legitimate specialization/separate concepts from unintended duplication.
- Navigate incoming + outgoing relationships: direct dependencies, indirect dependencies, formally derived relationships, realization chains, cross-layer relationships, change impact, missing traceability, semantic inconsistencies, duplication.
- Traceability ≠ formal derivation. Traceability is provenance; derivation is a normative rule-based inference.
- Preserve canonical element & relationship identity across views; document properties.

## Modelling Patterns & Anti-Patterns

**Patterns:** goal→outcome via capability; business process → application service (serving); application component → node (assignment); data object → artifact (realization); work package → goal/deliverable (realization); plateau aggregates architecture for a time span.

**Anti-patterns:** using assignment where realization is meant; serving across non-adjacent layers without derivation; modelling mission/vision as plain elements without specialization justification; duplicating an element per view; treating a permitted relationship as appropriate; confusing potential derivation with guaranteed validity; cross-layer relationship through a distinct third domain (prohibited by B.4).

## Semantic Validation

Validate deterministically where formal rules exist (relationship tables B.5, derivation DR/PDR, restrictions B.4). For semantic-judgement decisions, use explicit specification-based criteria — never the agent's own qualitative assessment as independent verification.

Positive tests: permitted combinations, valid derivations, correct viewpoint application. Negative tests: prohibited combinations, invalid direction, wrong element type, prohibited derivation, duplicate canonical identity, missing traceability. Boundary cases: grouping/location, passive-structure access, specialization inheritance, domain-restricted derivations.

The automated verification suite is `scripts/verify.sh`; it runs twice from clean initial states and emits machine-readable results.

## Architectural Coherence Review Protocol

Use when reviewing a model's architectural coherence beyond deterministic normative validation — any layer/aspect (motivation, strategy, business, application, technology, physical, implementation & migration) and any viewpoint. Layer- and viewpoint-agnostic.

Three-way responsibility (strict): `architecture-elicitation` owns stakeholder intent, evidence, elicitation completeness and approval (this protocol assumes an approved input and must not re-interview/re-approve); `archimate` (this skill) owns formal semantic validity, architectural coherence, relationship meaning and viewpoint relevance; `archi` owns technical operations, persistence and realization fidelity (reference, do not duplicate). Disambiguate "completeness": elicitation completeness -> elicitation; architectural completeness (connectivity/traceability representation) -> archimate.

Classify findings and never present a heuristic as a normative rule:
- **Normative violation** (deterministic; B.5, B.4, DR/PDR, duplicate identity, wrong type) -> model invalid; use validate_model.py/verify_suite.py/inspect_models.py.
- **Architectural defect** (permitted but semantically inappropriate/intent-inconsistent; labeled interpretation, not "verified").
- **Quality warning** (valid but coherence/connectivity/representation concern; heuristic).
- **Improvement opportunity** (optional enhancement, no correctness claim).
Heuristics (connectivity/isolation, naming, layout, prose consistency, graphified traceability) are NEVER normative violations. Deterministic validation applies only to normative rules; where it is insufficient, use explicit specification-based criteria and label the result architectural judgment — never upgrade a warning to a violation or a judgment to deterministic proof.

Regression cases (must flag with correct classification): (A) isolated goal G3 -> quality warning, not a violation (a goal may legitimately be unelaborated); (B) C2->G5 Realization -> architectural defect, NOT a normative violation (B.5 permits it — Constraint is a Requirement subtype; Example 19 — so it is invisible to normative checks and needs semantic reasoning); (C) R3 traceability not graphified (R3->P4 exists, R3->D3 is text-only) -> improvement opportunity or representation limitation (if no permitted relationship type exists), not a violation. Valid counterexamples that must NOT be flagged: Constraint->Goal Realization (C1->G1, valid per Example 19); isolated/terminal elements; Stakeholder<->Driver, Meaning<->Principle/Stakeholder, Value<->Stakeholder Associations; Outcome->Outcome Influence; a requirement with no realization yet.

Full decision procedure (Pass 0-5), layered applicability, all counterexamples, and reproducible test definitions (TC-A..TC-D, including TC-R1..TC-R4) are in `references/architectural-coherence.md`.

## Practical Examples (Reference Architecture)

A coherent, disposable reference architecture (`assets/`) demonstrates: motivation & strategy, mission/vision (specialized), goal/requirement realization, business/application/technology/physical architecture, implementation & migration, intra- & cross-layer relationships, end-to-end traceability, valid/invalid direct relationships, valid/potential/prohibited derivations, all official example viewpoints, canonical reuse across views, navigation & impact analysis, semantic validation. Positive and negative examples are included.

## Specification Version Differences (3.1 vs 3.2)

- **3.2 (TARGET, normative going forward):** the installed Archi 5.8.0/5.12 supports ArchiMate 3.2 (upstream: Archi 5 release blog + version history). Reviewed for additions/removals/corrections to metamodel, element definitions, relationship definitions, permitted combinations, derivation rules, viewpoints, conventions, customization/specialization.
- **3.1 (historical reference only):** the local PDF, fully studied historically; retained for the element/relationship/derivation literature and B.5 OCR.
- Differences are recorded version-specifically; incompatible rules are never silently combined. Where they differ, the applicable version (3.2) governs.
- **The matrix is a direct verified export of official Archi `relationships.xml` v3.2** (3,844 entries, set-equal 0 differences), `relationships-keys.xml` confirming the letter encoding, `archimate.ecore` the type definitions — NOT independent normative verification of the 3.2 spec; C226 B.5 remains normative authority; `b5_reconciliation.json` documents 0 genuine content differences under the corrected transposed orientation (the original 539 were orientation artifacts + 12 casing-normalization pairs; see `version_differences.md` Known Gaps).

Detailed diff: `references/version_differences.md`.

## Operational Capability Gaps

Installed Archi (5.8.0, `/opt/archi/Archi`) **native CLI** (`-application com.archimatetool.commandline.app`) supports: createEmptyModel, loadModel, saveModel, importModel/exportModel (`.archimate`), csv.import/export, xmlexchange.import/export, html.createReport, jasper.createReport.

**Headless operation:** resolved via `xvfb-run -a` (verified in the `archi` skill). All model providers (create/load/save/import/export/report) run headless under Xvfb; `--help` works without any display.

**Open Exchange XML import creates content (standards-based, verified):** The native CLI has no incremental CRUD commands, but the Open Exchange XML import mechanism **does create model content**. Verified headless: export a schema-valid model → insert a new `<element>` + `<relationship>` into the valid XML → import into an empty model (`--xmlexchange.import` + `--saveModel`) → the new element and relationship are created with name/documentation/properties preserved. This is **whole-model** creation/modification, not one-at-a-time CRUD. Schema validity is a precondition (a minimal XML missing propertyDefinitions fails SAX validation and imports nothing).

### jArchi 1.12 (installed, verified) closes several native-CLI gaps

`archi` documents that **jArchi 1.12 is installed** (`~/.archi/dropins/com.archimatetool.script*.jar`, built from pinned source, MIT) and registers the `script.runScript` provider, verified T01–T11 (combined native 33/33 + jArchi 11/11 + inspect_models 14/14, twice clean, headless under Xvfb). jArchi is a scripting extension **over the native CLI**, not a separate authority; it provides capabilities the native CLI alone lacks:

| Capability | Native CLI alone | Native CLI + jArchi (verified) |
|---|---|---|
| Create elements/relationships | Only via Open Exchange XML (whole-model) | Yes — `model.createElement`/`createRelationship` (T03) |
| Update attributes/docs/properties | No dedicated provider | Yes — `.attr`, `.prop`, `o.documentation` (T05) |
| Delete elements/relationships | No | Yes — `delete()` cascades (T04) |
| Incoming/outgoing navigation | No | Yes — `.inRels`/`.outRels` (T03/T04) |
| Graph traversal / dependency analysis | No | Yes — `children/parent/find/filter/selectors` (T03/T06/T07) |
| View creation / modification | No | Yes — `createArchimateView`, `add`, `duplicating` (T08) |
| ArchiMate semantic validation | No | **No** (correctly not asserted — jArchi is not a validator) |
| Derived-relationship computation | No | **No** (archimate skill computes these) |

**Genuine remaining gaps (not closed by jArchi, and not native-CLI defects):** ArchiMate **semantic validation and dependency/impact analysis are demonstrated operationally** via `scripts/validate_model.py` (model-level, on saved `.archimate` models) — direct B.5/duplicate/impact checks are reliable; the script derives ordered 2-step DR/PDR chains and PDR12 but does not compute transitive closure over derived relationships (3+ steps), so recompute 3+ step chains independently from `references/derivation.json`; impact closure includes all dependency codes including influence and is covered by `verify_production.py` (see Operating pitfalls). All of this is against the **direct verified export of official Archi `relationships.xml` v3.2**, NOT independent normative verification of every 3.2 B.5 cell (see Known Gaps). Remaining true gaps: (a) independent per-cell normative verification of the 3.2 B.5 matrix for pp. 166-171 (text-only, no detectable grid — `page.find_tables` returns empty; pp. 168+172 are reconciled via `page.find_tables`); (b) the jArchi fixture's `BusinessObject->BusinessProcess Realization` is flagged prohibited-per-matrix by the validator — a documented observation (not silently changing the archi skill's fixture) pending matrix/fixture semantic review; (c) jArchi 1.12 documented quirks: 3-arg `createElement(type,name,folder)` does not relocate into a folder (lands at root); `children("connection")` type-filter and connection `.relationship` accessor return 0/none (verify connections via `children()` total or Open Exchange XML `sourceConnection`).

**Schema validity ≠ semantic correctness.** The import and XSD validation prove the element/relationship was created and structurally valid. Whether a specific relationship is *semantically appropriate* per the B.5 table (right type/direction for this situation) is adjudicated by this skill's deterministic rules, not by the import or by jArchi. Note: the B.5 matrix used is the **direct verified export of official Archi `relationships.xml` v3.2**; independent normative verification of pp. 168+172 is complete via `page.find_tables()` (see `references/b5_reconciliation.json`), and pp. 166-171 remain text-only/partial. `verify_suite.py` enforces the rules as encoded (3.1-study/implementation-based). CLI/jArchi enforce only persistence/import/edit.

**Cross-skill capability rule (establish and follow):** cross-skill capability assumptions must be based on **current installed skill contracts and verification evidence**, not on historical session context or memory. This audit's findings supersede any earlier assumption: e.g., `architecture-elicitation` IS installed (at `skills/architecture/architecture-elicitation/`), and jArchi 1.12 IS installed/verified. Verify the actual skill directory and scripts before asserting an installed skill, its path, or a capability.

The `archi` skill (`/home/sjefsharp/.hermes/profiles/architect/skills/archi`, incl. its jArchi section 9a and the `archi` skill's jArchi reference) is the verified delegation target for technical CLI operations and jArchi scripting. Semantic competence (element/relationship selection, derivation computation, viewpoint selection, semantic validation) remains this `archimate` skill's responsibility and is demonstrated separately.

**Separation of skills:** `archimate` = normative language knowledge, semantic reasoning, architectural modelling, derivation computation, viewpoint selection, and semantic validation. `archi` = technical model operations (CLI providers + jArchi scripting), persistence, verification, and its jArchi extension. `architecture-elicitation` = stakeholder discovery/approval; it IS installed at `skills/architecture/architecture-elicitation/` (verify_architecture_elicitation.py, verification-results.json). It owns stakeholder intent, evidence, elicitation completeness and approval — NOT semantic validity/coherence (this skill) and NOT technical persistence/realization fidelity (`archi`). Model-internal completeness (e.g., graph connectivity, traceability representation) is an architectural-coherence concern owned here, distinct from elicitation completeness. This skill never performs technical CLI/jArchi operations; when a semantic conclusion must be persisted, it advises *what* and `archi` (CLI or jArchi) executes *how* via Open Exchange XML, verified CLI providers, or jArchi scripts.

### Representation and acceptance rules

- **A view's native viewpoint must be explicitly assigned.** `createArchimateView(name)` leaves the native Viewpoint unset; the four original views were all `viewpoint=None`. The `archi` skill owns the native assignment (`view.setViewpoint(id)`) and reopen/XML verification; `archimate` owns viewpoint selection and whether the view answers the stakeholder concern. An unassigned view is a representation gap, not a semantic violation, and must not be reported as a semantic error.
- **Export, OCR, pixel analysis, or structural validation do not establish human readability.** Visual acceptance is a separate domain. If actual visual inspection is unavailable, mark visual acceptance UNVERIFIED and request human review; never substitute a passing export/OCR/pixel result for it.
- **Custom properties are metadata, not built-in attributes.** `manifestId`, `status`, `traceability`, and `rationale` are custom properties used for canonical identity, status, traceability, and rationale; `name`, `documentation`, `id`, `bounds`, and `viewpoint` are built-in. External Markdown frontmatter can duplicate them. Treat the native model as authoritative, track synchronization risk, and verify by re-parsing and matching `manifestId`, not internal IDs.
- **A passing suite is not acceptance of the integration.** Deterministic checks can pass while a view is unassigned, a gate record is missing, or a visual defect exists. Report the verification domain and result separately; do not upgrade a structural PASS into semantic, visual, or human acceptance.

## Verification Suite

Five complementary, deterministic verification mechanisms (each runnable twice from clean states; all wired into `scripts/verify.sh`):

1. **Semantic rules** — `scripts/verify.sh` / `verify_suite.py`: positive/negative/boundary/derivation tests against `references/relationship_tables.json` (B.5 — **direct verified export of official Archi `relationships.xml` v3.2, set-equal 3,844 entries / 0 differences; C226 B.5 remains the normative authority — see `b5_reconciliation.json` — corrected transposed orientation reconciles 720/720 with 0 genuine content differences (original 539 were orientation artifacts + 12 casing)**) and `references/derivation.json` (DR/PDR + B.4 — 3.1-study/implementation-based). Currently **72/72 passing** (35 catalog/engine cases + 17 derivation cases + 20 viewpoint evaluations, including seven B.4 engine-chain cases), reproducible. Tests the rules as encoded — a **representative subset**, not full matrix coverage, and not independent 3.2-spec verification (see `b5_reconciliation.json`).
2. **jArchi scripting** — `archi`'s `scripts/verify-jarchi-cli.sh`: T01–T11 (provider registration, headless execution, CRUD, navigation, traversal, views), all pass; combined with native via `verify-all.sh` (native 33/33 + jArchi 11/11 + inspect_models 14/14, twice clean).
3. **Operational evidence** — the `archi` skill's `scripts/verify-archi-cli.sh` (headless-native, `xvfb-run -a`, timeout-guarded) exercises CLI providers; this skill's `assets/operational_verification.md` records the Open Exchange XML round-trip and element-creation-via-import evidence.
4. **Model-level semantic validation** — `scripts/validate_model.py` + `scripts/validate_model_demo.py` + `scripts/verify_production.py`: load a real saved `.archimate` model and check DIRECT relationships against the B.5 matrix, detect duplicate canonical identities, and run dependency/impact closure over serving/access/flow/triggering/realization/assignment/influence. The production engine derives ordered 2-step DR/PDR chains and PDR12 (covered by `verify_production.py`), but it does **not** compute transitive closure over derived relationships (3+ steps); recompute those from `references/derivation.json` when they matter. On a valid model (PASS) and an invalid model (FAIL: prohibited Goal->Node assignment + duplicate), reproducible twice clean. The production/coherence regression runs the real validator (not the demo) on synthetic models and on a disposable projection of the immutable AI News Bulletin manifest: 0 prohibited / 0 duplicates, G3 isolated as a warning (not a violation), C2->G5 B.5-permitted but flagged as an architectural defect requiring semantic review, R3 traceability as a representation limitation, TC-D (P1/P2→O1 Realization is B.5-permitted; quality warning/possible architectural defect pending intent confirmation, not a normative violation), and TC-Cx/TC-R1..R4 valid counterexamples accepted — 22/22 checks.

5. **Production/fixture coherence regression** — `scripts/verify_production.py` (22 checks) is the integration test that exercises the production validator and the approved manifest fixture. It asserts TC-A (G3 isolated -> quality warning, not a normative violation), TC-B (C2->G5 Realization is B.5-permitted, so invisible to normative checks; architectural defect/interpretation requiring semantic review), TC-C (R3->P4 exists, R3->D3 is text-only; Requirement->Driver serving is not permitted, so a representation limitation/improvement, not a violation), TC-D (P1/P2->O1 Realization is B.5-permitted; quality warning/possible architectural defect pending intent confirmation, not a normative violation), and the valid counterexamples TC-Cx/TC-R1..R4 (no findings). `scripts/verify.sh` runs it twice and requires identical output.

**Harness behavior to preserve (verified properties):**

- **B.4 chain provenance is resolved per orientation.** `validate_model.py` computes the original three-element chain before applying B.4: in-line rules (DR1/DR2/DR3/DR5/DR7/DR8, PDR1/PDR3/PDR6/PDR7/PDR8/PDR9/PDR10) traverse r1 then r2; opposing rules (DR4/DR6/PDR2/PDR11) traverse r2 backwards (end = r2.source); PDR4/PDR5 start at r2.source. Provenance (`start`/`middle`/`end`) and the B.4 domain checks must use that chain, not the derived edge — using `r2.target` for an opposing chain collapses it and hides R15/R16. `verify_suite.py` has seven B.4 engine-chain cases, including a DR4 opposing chain with a Strategy middle that R15 must catch.
- **Relationship endpoints resolve as `Relationship`.** The validator's concept map includes every relationship ID as type `Relationship`, and direct validation resolves endpoints through it, so a relationship can be a source or target (PDR6 b→r1) instead of raising `KeyError` or being reported dangling. The suite asserts `derivation: relationship endpoint resolves (no KeyError, PDR6 b->r1)`.
- **The production manifest is explicit and optional.** `verify_production.py` reads `ARCHIMATE_MANIFEST` or `--manifest` and has no hardcoded machine-local path. With a manifest it runs 22/22 including the 15 fixture/coherence checks; without one it runs the 7 synthetic checks and prints 15 SKIP, exiting 0; `--require-manifest` fails on a missing manifest for CI. An explicitly supplied manifest path (CLI or env) that points to a nonexistent file FAILs instead of silently degrading to skip — only omitting both sources legitimately skips fixture checks. `verify.sh` forwards the manifest when set and never falls back to a local path. `verify_production.py` reads `ARCHIMATE_MANIFEST` or `--manifest` and has no hardcoded machine-local path. With a manifest it runs 22/22 including the 15 fixture/coherence checks; without one it runs the 7 synthetic checks and prints 15 `[SKIP]`, exiting 0; `--require-manifest` fails on a missing manifest for CI. `verify.sh` forwards the manifest when set and never falls back to a local path.
- **`verify.sh` creates its cache directory** (`mkdir -p "$SCRIPT_DIR/cache"`) before writing run artifacts, so the clean-run and production outputs exist on the first invocation.
- **Honest SKIP/status reporting.** `verify.sh` must not print `ALL TESTS PASSED` or exit 0 when material checks are SKIPPED, UNVERIFIED, or BLOCKED; compute the verdict from per-check statuses, and run CI with `--require-manifest` so an absent manifest fails instead of silently degrading to 7 synthetic checks + 15 SKIP. An explicitly supplied manifest path (CLI or env) that points to a nonexistent file FAILs instead of silently degrading — only omitting both sources legitimately skips fixture checks.
- **`verify-archi-cli.sh` encodes JSON with `json.dumps`** (`json_string`) and re-parses every per-test record plus `summary.json`, failing on invalid JSON; it detects the Archi version/build from the installed `com.archimatetool.commandline_*.jar` (T2 accepts the detected value) and discovers the template from the versioned `com.archimatetool.templates_*` directory, so records reflect the actual install instead of a pinned build.
- **`verify-all.sh` preserves existing jArchi checkouts.** It reuses a valid checkout at `$REPO` and never `rm -rf` a directory that may be a user working copy; if the path exists but is unusable, it provisions a fresh clone beside it and leaves the original untouched. Clean total: 58/run × 2 = 116/116.

**Round-trip claim (corrected):** the documented round-trip is **count-preserving and type-distribution-preserving** (element/relationship/property/documentation/view counts matched), not proven **content-level lossless** — full byte/content equality was not verified (IDs/content diffs not exhaustively compared). Treat "count-preserving" as the supported claim; do not assert "lossless" without a content diff. Schema-valid import ≠ semantic correctness, and import ≠ derivation.

Structural/operational verification (does the model persist/import/edit correctly via CLI/jArchi) is distinct from **semantic verification** (is the relationship/derivation valid per the specification). The latter is `verify_suite.py` (and jArchi is not a validator). Do not infer semantic correctness from successful schema validation, import, or jArchi edit operations. Interpretive decisions are not deterministically verifiable and are flagged as such. Cross-skill capability claims must rest on current installed contracts + verification evidence, not historical context.

**Operating pitfalls that cost time (generalizable):**
- **Verify skill existence in the whole tree, not one assumed path.** When assessing whether a skill is installed/registered, search the entire skills root recursively (`find <skills-root> -name SKILL.md`) before concluding it is missing — skills may live under category subdirectories, so a flat `skills/<name>/` assumption is unreliable (it has produced false "not installed" conclusions).
- **Assert only the weakest thing actually proven.** Label each verification/coverage/baseline claim with what was actually checked, and do not upgrade a weaker result (a count, a coverage tally, an implementation-derived matrix) into a stronger one (lossless, complete, independent normative verification) without the specific missing evidence — see the tiered coverage note and the round-trip caveat.
- **When correcting an existing artifact, change only what the correction affects.** Reuse existing verified evidence; do not re-run unaffected tests or regenerate untouched outputs.
- **When authoritative reference content sits behind an authentication/login wall, escalate via Clarify with a specific request (the PDF or an accessible URL) rather than repeatedly attempting alternate retrieval routes; record what was partially obtainable (e.g., reference cards) as partial and the remainder as blocked, rather than treating the gap as closed or retrying endlessly.**
- **Keep every cited count and result in sync with the verification suite — and re-run it twice clean — whenever the suite or any cited number changes; grep for stale numbers, because a prose count that disagrees with the suite is invisible to the suite itself but obvious to a grep.**
- **B.5 matrix orientation must be verified empirically before trusting any cell mapping:** compare the extracted normative pairs against the implementation matrix in BOTH orientations (col1=From vs col1=To); the orientation with near-100% match is correct. Character extraction being correct (letters read exactly from cells) does NOT mean semantic cell mapping is correct — OCR agreement establishes extraction, not source/target orientation. Normalize element-name casing (`CourseofAction` ↔ `CourseOfAction`) before declaring a pair "missing"; casing-only pairs are normalization artifacts, not content differences.
- **When adding, renaming, or removing a section or editing a table of contents, verify every internal link resolves with a checker using the GitHub anchor algorithm (lowercase; strip punctuation except letters, digits, hyphens and underscores; spaces to hyphens; KEEP underscores — dropping them is a common bug); a TOC entry pointing to a heading that does not exist or was renamed is a silent break, so validate links before finishing.**
- **Parse .archimate by local tag name, not namespace: model elements and relationships are unprefixed <element> whose type lives in xsi:type (relationships carry source/target; folders are <folder>; views are ArchimateDiagramModel), so filtering by the archimate namespace returns zero elements — the type appears only inside xsi:type. Historical namespace-filtered parsers reported 0 view objects/connections for native models even when views were populated. The current `inspect_models.py` parses local tags and nested `<sourceConnection>` elements, reports objects/connections, and detects dangling/direction/bounds defects; `verify_inspect_models.py` (14 checks) guards it. Use the local-tag parser for view content. (Why: the root declares an `archimate` prefix, but child elements are unprefixed and connections are nested inside `<child>`; the type lives in xsi:type.)
- **`page.find_tables()` only grids detectable pages.** On ArchiMate spec B.5 pages with no detectable borders (e.g., C226 pp. 166-171), `find_tables` returns empty even though matrix text is present — do not conclude the page is empty; fall back to text extraction or OCR with column-alignment validation. Always verify column orientation (col 1 row-labels = To/target; header row = From/source — matrix is transposed) before trusting any cell mapping.
- **Do not treat a validator's `derived_relationships` array as a result without checking its chain logic.** The current `validate_model.py` uses ordered pairs (r1 then r2) with the opposing-rule patterns (DR2-DR8, PDR1-PDR11, PDR12), so it handles 2-step chains in either relationship order and grouping fan-out; it does **not** compute transitive closure over derived relationships, so a 3+ step chain (e.g. a->b->c->d) yields only a->c and b->d, not a->d. It implements the 20-rule catalog, not independent normative verification of every B.5 cell. `verify_production.py` asserts DR2, PDR12, the impact closure (including influence) and the fixture cases; for 3+ step chains, recompute independently from `references/derivation.json` using `r2.source == r1.target`. (Why: the historical co-target loop shared a target but was not a causal chain; the current ordered-pair engine avoids that, while the remaining limitation is transitive closure, not pair ordering.)
- **Do not assume an impact/closure result is complete without checking the edge codes.** The production closure includes serving (v), access (a), flow (f), triggering (t), realization (r), assignment (i) and influence (n). A regression omitted influence, so Goal was missing from Customer's downstream while BusinessObject was present. `verify_production.py` asserts both are reached.
- **A passing demo fixture is not proof of the production validator's behavior.** Run the production script on the same fixture and inspect its output; `validate_model_demo.py` is a demo, while `verify_production.py` exercises the production validator on synthetic and fixture models. (Why: separate code paths/inputs can diverge; a demo does not exercise the production logic. The current suite runs both, with the production script as the integration gate.)
- **Assert view membership/content, not just view names/counts.** A manifest/conformance check that only verifies four named views can pass on empty or miswired diagrams. (Why: names/count are necessary but not sufficient; the element/relationship sets are the actual viewpoint content.)
- **A docstring is not an assertion: a check that claims 'expected element membership' may only verify view names/counts.** Read the actual assertions and run a counter-example (empty or miswired view) before trusting the check. (Why: docstrings describe intent; the code may implement a weaker property; a passing run on the current model does not prove the check catches a defect.)
- **Pin machine-readable artifacts to tagged releases, not mutable master.** When re-fetching official artifacts (e.g., Archi's `relationships.xml`, `relationships-keys.xml`, `archimate.ecore`, `viewpoints.xml` from `archimatetool/archi`), use a pinned tag (`release_5.8.0`) rather than `master`. Master can receive post-release normalization commits (line-ending changes, etc.) that alter bytes without changing semantics; content may be set-equal but provenance is not reproducible unless pinned. Record the tag commit sha for auditability.
- **A model-specific workaround is not automatically a reusable skill rule.** Before adding a new rule/script, check whether the ACRP, derivation catalogue, or viewpoint catalogue already covers the principle; add a reusable script only when the gap recurs across models. (Why: one-off reasoning should not bloat the skill with session-specific logic; the skill is class-level.)

**Concrete deterministic regeneration procedure (machine-readable artifacts):**
1. Fetch the artifact from the pinned commit SHA (immutable), not master:
   `curl -sL "https://raw.githubusercontent.com/archimatetool/archi/<commit-sha>/com.archimatetool.model/model/<artifact>" -o /tmp/<artifact>`
2. Record its sha256: `sha256sum /tmp/<artifact>`
3. Regenerate and verify set-equality: `python3 scripts/generate_relationship_matrix.py` — exits 0 iff reproducible and set-equal with `references/relationship_tables.json` (3,844 entries, 0 differences vs the pinned source).
4. Record in `references/relationship_tables.json` `sources`: pinned_url, pinned_tag, pinned_commit (full sha), and sha256 artifact_checksums per artifact plus the canonical allowed_relationships checksum.

## Source Traceability

Every formal rule cites its spec section (Ch. 3-15, App. A-E). Element definitions → Ch. 4-13; relationship definitions → Ch. 5 + App. B.5; derivation rules → App. B.2-B.3; restrictions → App. B.4; viewpoints → Ch. 14 + App. C; customization → Ch. 15; notation → App. A; version changes → App. E.

Reference documents (load selectively):
- `references/metamodel.md` — generic metamodel & element inventory
- `references/elements.md` — full element semantics & selection guidance
- `references/relationships.md` — relationship definitions & direction
- `references/relationship_tables.json` — machine-readable allowed-combination matrix (direct verified export of official Archi `relationships.xml` v3.2, set-equal 0 differences).
- `references/b5_reconciliation.json` — saved C226 B.5 vs implementation reconciliation output: 720 normative entries; CORRECTED transposed orientation reconciles 720/720 with 0 genuine content differences (original inverted orientation 181/539 — superseded); 12 CourseofAction/CourseOfAction casing-normalization pairs; falsification confirmed transposition (see `orientation` and `falsification` blocks)
- `references/derivation.json` — machine-readable DR/PDR rules
- `references/viewpoints.md` — complete viewpoint catalogue
- `references/version_differences.md` — 3.1 vs 3.2 diff + Archi 5.8.0 3.1-schema compatibility
- `assets/reference_architecture.md` — semantic reference architecture & views
- `assets/operational_verification.md` — verified CLI capabilities, Open Exchange XML round-trip & element-creation-via-import evidence, genuine remaining gaps, and model-level semantic validation (`scripts/validate_model.py`)
- `scripts/validate_model.py` / `scripts/validate_model_demo.py` / `scripts/verify_production.py` — model-level semantic validation (direct vs B.5 matrix, duplicate identity, dependency/impact closure over all dependency codes incl. influence; ordered 2-step derivations + PDR12, no 3+ step transitive closure); `verify_production.py` is the production/fixture integration test; wired into `verify.sh` as phase 2/3
- `assets/final_report.md` — prior comprehensive final report
- `references/spec-verification.md` — reproducible procedure to verify/update normative rules against an authoritative PDF and propagate to `derivation.json` + targeted tests (see the B.5 graphical-matrix caveat above).
- `references/architectural-coherence.md` — reusable Architectural Coherence Review Protocol: three-way responsibility boundary, normative vs architectural defect vs warning vs improvement classification, deterministic-vs-semantic division, Pass 0-5 procedure, layered applicability, the three regression cases (isolated goal; semantically inconsistent C2->G5 Realization; non-graphified R3 traceability) with valid counterexamples, and reproducible test definitions.