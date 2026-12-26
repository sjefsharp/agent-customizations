# Operational Verification — Archi Native CLI (Xvfb headless)

> All capabilities below were practically verified by executing `/opt/archi/Archi -application com.archimatetool.commandline.app` under `xvfb-run -a` (virtual display, DISPLAY unset). Disposable, isolated models were used; the source fixture was never modified.

## Table of Contents

- [Invocation contract (verified)](#invocation-contract-verified)
- [Capability inventory (all verified under headless Xvfb)](#capability-inventory-all-verified-under-headless-xvfb)
- [Open Group ArchiMate Open Exchange File Format (studied)](#open-group-archimate-open-exchange-file-format-studied)
- [Round-trip fidelity experiment (count-preserving, verified)](#round-trip-fidelity-experiment-count-preserving-verified)
- [Element/relationship creation via Open Exchange XML import (standards-based, verified)](#elementrelationship-creation-via-open-exchange-xml-import-standards-based-verified)
- [Remaining genuine gaps (not native-CLI defects; semantic/derivation domains)](#remaining-genuine-gaps-not-native-cli-defects-semanticderivation-domains)
- [jArchi 1.12 reconciliation](#jarchi-112-reconciliation)
- [Model-level semantic validation (scripts/validate_model.py)](#model-level-semantic-validation-scriptsvalidate_modelpy--verified)
- [Verification edge cases (headless-specific)](#verification-edge-cases-headless-specific)
- [Where results live](#where-results-live)

## Invocation contract (verified)

```bash
xvfb-run -a /opt/archi/Archi \
  -application com.archimatetool.commandline.app \
  -consoleLog -nosplash \
  [options...]
```
- `--help` works with no display at all (exit 0).
- All model providers require a virtual display; `xvfb-run -a` provides it (verified failure without one: `SWTError: No more handles`).
- Provider execution order: load/create (10) → import (20) → export/report (40) → save (50). First occurrence of a repeated option wins.
- Exit codes are unreliable (0 returned on many failures); always check `-consoleLog` output and produced artifacts.

## Capability inventory (all verified under headless Xvfb)

| # | Provider | Option | Verified result |
|---|---|---|---|
| 1 | Create Empty Model | `--createEmptyModel [template]` | Creates 1015-byte empty model with 8 folders; from template includes Strategy/Business folders |
| 2 | Load Model | `--loadModel <file>` | Loads 96-element fixture; missing file = silent, no current model; invalid file = SAXParseException in output |
| 3 | Save Model | `--saveModel <file>` | Saves current model; no current model = no file produced |
| 4 | Import Archi Model | `--importModel` (+`.update`, `.updateAll`) | Imports 96-element model; update/updateAll accepted |
| 5 | Import from CSV | `--csv.import <file|dir>` | ID-based reconciliation only; into empty model = nothing persisted; onto source = no duplicates, element set identical |
| 6 | Import Open Exchange XML | `--xmlexchange.import <file>` | Schema-validated on import; imports elements + relationships |
| 7 | Export to CSV | `--csv.export <dir>` | elements.csv/properties.csv/relations.csv; deterministic; BOM/CRLF/delimiter options work |
| 8 | Export Open Exchange XML | `--xmlexchange.export <file>` | Schema-validated (`Validating... Validated!`); `xsi:schemaLocation` to Open Group XSD |
| 9 | HTML Reports | `--html.createReport <dir>` | index.html + view images (1 PNG per view); non-fatal template notices |
| 10| Jasper Reports | `--jasper.createReport <dir>` | PDF/HTML formats; locale option |

## Open Group ArchiMate Open Exchange File Format (studied)

- Standards-based exchange format (Open Group XSD `archimate3_Diagram.xsd`).
- Scope: elements, relationships, diagrammatic information; excludes vendor-specific features.
- **Not** a persistent format; conveys instance data for tool-to-tool exchange.
- XML structure: `<model>` with `<name>`, `<elements>` (each `<element identifier=... xsi:type=...>` with `<name>`, `<properties>`), `<relationships>` (each `<relationship identifier=... source=... target=... xsi:type=...>`), folder organization optional.
- Archi's native `.archivate` format differs: elements/properties inline, relationships stored as relationship-typed elements, diagrams as `<child>`/`<bounds>`/`<sourceConnection>`.

## Round-trip fidelity experiment (count-preserving, verified)

Source fixture: 96 native elements / 45 model relationships / 9 views (diagrams) / 233 properties / 18 documentation entries / model name "AI Daily Intelligence — Motivation & Strategy".

| Aspect | Source | After XML export → import | Status |
|---|---|---|---|
| Model name + id | preserved | preserved | ✅ |
| Model elements | 96 | 96 (identical xsi:type distribution) | ✅ |
| Model relationships | 45 | 45 (Influence19, Serving9, Realization7, Access6, Flow2, Assignment2) | ✅ |
| Views/diagrams | 9 | 9 | ✅ |
| Diagram objects/connections | 95/44 | 95/44 | ✅ |
| Element documentation | 18 | 18 | ✅ |
| Element properties | 233 | 233 | ✅ |
| Folder structure | 9 | 9 | ✅ |

**Caveat (count-preserving, not proven lossless):** the table confirms COUNT and TYPE DISTRIBUTION preservation, but full byte/content equality (per-ID, per-value, per-text diffs) was not exhaustively verified. Treat this as a count-preserving round-trip, not a proven content-level losslessness claim. XML import establishes **syntactic** validity (XSD) only, not ArchiMate semantic correctness. Semantic validation remains the `archimate` skill's responsibility (relationship tables B.5 — a direct verified export of official Archi `relationships.xml` v3.2, set-equal 0 differences; C226 B.5 remains the normative authority — see `references/b5_reconciliation.json` for the corrected transposed-orientation reconciliation: 720/720 exact, 0 genuine content differences; derivation rules B.2-B.3; restrictions B.4). jArchi is also not a validator.

## Remaining genuine gaps (not native-CLI defects; semantic/derivation domains)

**Native CLI alone** cannot do element/relationship CRUD, navigation, or view creation — but **jArchi 1.12 (installed, verified T01–T11) closes those** via `script.runScript`. The genuine remaining gaps are semantic/derivation domains that belong to the `archimate` skill (not native-CLI or jArchi defects):

- ArchiMate semantic validation — jArchi does not enforce relationship tables/derivation/restrictions (EMF rejects direction errors, but that is structural, not full semantic validation)
- Derived-relationship computation (valid/potential/prohibited per B.2–B.3) — jArchi navigates but does not derive
- jArchi 1.12 quirks: 3-arg `createElement(type,name,folder)` does not relocate into a folder (lands at root); `children("connection")` type-filter and connection `.relationship` accessor return 0/none (verify connections via `children()` total or Open Exchange XML `sourceConnection`)
- CSV import creates nothing from an empty model (reconcile-only by element ID)

These are operational gaps that `archi` (via jArchi) or the `archimate` skill (semantic/derivation) address; they are not unresolved native-CLI tooling defects for the CRUD/navigation/view capabilities.

## jArchi 1.12 reconciliation

jArchi 1.12 is **installed** (`~/.archi/dropins/com.archimatetool.script*.jar`, built from pinned source, MIT) and **verified T01–T11** (combined with native via `verify-all.sh`: native 33/33 + jArchi 11/11 + inspect_models 10/10, twice clean, headless under Xvfb). It is a scripting extension over the native CLI, not a separate authority.

It closes several native-CLI gaps via `script.runScript`:
- **Create:** `model.createElement` / `model.createRelationship` (T03) — element/relationship creation with stable `id-*` IDs
- **Update:** `.attr`, `.prop`, `o.documentation` (T05)
- **Delete:** `element.delete()` cascades to relationships (T04)
- **Navigation:** `.inRels`/`.outRels`, `.source`/`.target` (T03/T04)
- **Traversal/analysis:** `children/parent/find/filter/selectors` (T03/T06/T07)
- **Views:** `createArchimateView`, `add`, `duplicating` (T08)

It does **not** provide ArchiMate semantic validation (not a validator) or derived-relationship computation (the `archimate` skill does these). Documented quirks: 3-arg `createElement(type,name,folder)` does not relocate into a folder (lands at root); `children("connection")` type-filter and connection `.relationship` accessor return 0/none (verify via `children()` total or Open Exchange XML `sourceConnection`).

## Verification edge cases (headless-specific)

- `abortOnException` (`-a`) with a missing load file: throws `IOException` and exits 1 (not 255 as with a real display). Error is still detected via console output.
- One XML-export invocation hit a 120s timeout under Xvfb (transient); a repeated XML export with lang/folders completed successfully. XML export capability itself is verified.

## Element/relationship creation via Open Exchange XML import (standards-based, verified)

The native Archi CLI has **no incremental element/relationship CRUD commands**. However, the standards-based Open Exchange XML import mechanism **does create model content**. Verified headless (`xvfb-run -a`):

1. Export a schema-valid model to Open Exchange XML (`--xmlexchange.export`).
2. Insert a new `<element>` + `<relationship>` into the valid XML (preserving schema validity).
3. Import the modified XML into an empty model (`--xmlexchange.import` + `--saveModel`).

Result: the new BusinessActor was **created** with its name, property value (`test-owner`), and documentation all preserved; the new Assignment relationship was created. This demonstrates standards-based element/relationship **creation/modification** via whole-model import.

Critical distinctions this preserves:
- **Schema validity ≠ semantic correctness.** The import proves the element was created and the XML was XSD-valid. Whether the Assignment is *semantically appropriate* per the ArchiMate 3.1 B.5 relationship table (e.g., is this the right relationship type/direction for this architectural situation?) is adjudicated by the `archimate` skill's deterministic rules — not by the import.
- **Whole-model, not incremental.** Element creation via Open Exchange XML requires constructing/modifying a complete valid XML document; there is no one-element-at-a-time CLI command. Element *removal* is not directly available (would require re-import without that element).
- **Schema validity is required:** a hand-crafted minimal XML without propertyDefinitions failed SAX validation (identity-constraint: `propid-1` not found) and imported nothing — confirming schema validity is a precondition, not a semantic guarantee.

## Genuine remaining gaps (NOT supported by the native CLI's 10 providers)

- Incremental element/relationship CRUD (one at a time, without whole-model import)
- Relationship navigation/query (incoming/outgoing traversal, graph traversal, dependency analysis, impact analysis)
- Derived relationship computation (valid/potential/prohibited per B.2-B.3)
- Viewpoint application / view creation/modification via CLI
- Element removal without re-importing a modified model

These are architectural reasoning/operations the `archimate` skill performs semantically (derivation computation, viewpoint selection, validation via `verify_suite.py`) and that remain operationally unavailable via native CLI without additional tooling approval.

## Model-level semantic validation (scripts/validate_model.py) — verified

Beyond the rule-based suite (`verify_suite.py`, which tests encoded rules) and the jArchi operational suite (T01–T11, technical CRUD/nav/traversal/views/persistence), a **model-level semantic validator** (`scripts/validate_model.py` + `scripts/validate_model_demo.py`) loads a real saved `.archimate` model and checks semantics that the structural layer does NOT:

- **Direct relationships** vs the B.5 allowed-combination matrix (`references/relationship_tables.json`, letter codes via `relations_raw`) → flags **prohibited** relationships and **not-in-matrix/dangling** pairs.
- **Derived-relationship computation** (DR/PDR + B.4) over explicit chains → reports valid/potential/prohibited derived relationships (not injected).
- **Duplicate canonical identity** (same type+name) → review flag.
- **Dependency/impact analysis** → transitive upstream/downstream dependency closure for a target element.

Demonstrated (`scripts/validate_model_demo.py`, wired into `verify.sh` phase 2, run twice clean and reproducible, exit 0):
- **Valid model** (Customer--Influence-->Goal, Customer--Access-->Order): **PASS** (exit 0), 0 prohibited, 0 duplicates.
- **Invalid model** (adds Goal--Assignment-->Node + duplicate BusinessActor "Customer"): **FAIL** (exit 1), flags the prohibited assignment (Goal→Node allowed=association) and the duplicate identity.
- **Impact analysis** on Customer: downstream=1 (BusinessObject via access), upstream=0 (influence is not a dependency edge).
- **jArchi fixture (informational):** the validator **flags the fixture's `BusinessObject→BusinessProcess Realization` as prohibited-per-matrix** (matrix allows association only). This demonstrates the semantic layer catching a relationship the structural/jArchi layer (T01–T11) did **not** flag — a concrete instance of "schema/structural validity ≠ semantic correctness." Recorded as a documented observation; the archi skill's fixture was **not** modified (out of scope), pending matrix/fixture semantic review.

**Provenance caveat (honest):** the matrix is a direct verified export of official Archi `relationships.xml` v3.2 (set-equal 0 differences); C226 B.5 remains the normative authority — see `references/b5_reconciliation.json` for the corrected transposed-orientation reconciliation (720/720 exact, 0 genuine content differences; pp. 166-171 partial). The validator enforces the rules **as encoded** (consistent with `verify_suite.py`). "Prohibited" = not permitted by the encoded matrix.

## Where results live

- `archi` skill: `scripts/verify-archi-cli.sh` (headless-native, xvfb-run, timeout-guarded), `references/providers.md`, `references/sources.md`, `SKILL.md`.
- `archimate` skill: `scripts/verify_suite.py` (semantic rules: relationship tables B.5, derivation DR/PDR, restrictions B.4), `assets/reference_architecture.md`, `assets/final_report.md`.
