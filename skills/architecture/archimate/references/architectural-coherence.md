# Architectural Coherence Review Protocol (ACRP)

Reusable, layer- and viewpoint-agnostic procedure for reviewing a model's architectural coherence beyond deterministic normative validation. Applies to every aspect/layer (motivation, strategy, business, application, technology, physical, implementation & migration) and every viewpoint (basic, motivation, strategy, implementation & migration).

The regression cases and counterexamples below are grounded in one prior motivation model (29 elements / 28 relationships) and are stated as reusable patterns, not model-specific rules; reuse the constructs and classifications, not the specific counts or element IDs, because a fresh model may differ.

## Table of Contents

- [1. Three-way responsibility boundary (strict)](#1-three-way-responsibility-boundary-strict)
- [2. Classification — never present a heuristic as a normative rule](#2-classification-never-present-a-heuristic-as-a-normative-rule)
- [3. Deterministic vs semantic](#3-deterministic-vs-semantic)
- [4. Procedure (Pass 0-5)](#4-procedure-pass-0-5)
- [5. Regression cases (must be flagged with correct classification)](#5-regression-cases-must-be-flagged-with-correct-classification)
- [6. Valid counterexamples (must NOT be flagged as defects/violations — anti-overrestriction)](#6-valid-counterexamples-must-not-be-flagged-as-defectsviolations-anti-overrestriction)
- [7. Layered applicability](#7-layered-applicability)
- [8. Reproducible test definitions (for execution; see §9)](#8-reproducible-test-definitions-for-execution-see-9)
- [9. Execution status and limitation](#9-execution-status-and-limitation)
- [10. Report template](#10-report-template)

## 1. Three-way responsibility boundary (strict)

| Question | Owner | This protocol must NOT |
|---|---|---|
| Is the stakeholder intent/evidence complete, and is it approved? | `architecture-elicitation` | re-interview, re-judge evidence, re-approve |
| Is the content formally valid, semantically coherent, meaningfully related, viewpoint-appropriate? | `archimate` (this skill) | — (this is our scope) |
| Did the model persist/import/export/realize faithfully (technical, structural)? | `archi` | duplicate technical verification; may reference its results |

Completeness is overloaded and must be disambiguated:
- Elicitation completeness (did we capture intent/evidence/approval) -> `architecture-elicitation`.
- Architectural completeness (is the model graph coherent: connectivity, traceability representation) -> `archimate`.
Do not let one masquerade as the other.

## 2. Classification — never present a heuristic as a normative rule

| Category | Basis | Deterministic? | Consequence |
|---|---|---|---|
| Normative violation | B.5 permitted combination/direction, B.4 restriction, DR/PDR derivation, duplicate canonical identity, wrong element type | Yes (local validator/suite plus the archi skill's structure checker) | Model is **invalid** per the language |
| Architectural defect | Permitted but semantically inappropriate / intent-inconsistent element or relationship (needs specification-based criteria + reasoning) | No — labeled interpretation | Defect; not "verified" |
| Quality warning | Valid model with a coherence/connectivity/representation concern (heuristic) | No | Warning; not a violation |
| Improvement opportunity | Optional enhancement, no correctness claim | No | Recommendation |

Explicit heuristics that are NEVER normative violations: element/relationship connectivity and isolation, naming/formatting, diagram layout, prose "consistency," and whether traceability is graphified. B.5 / DR / PDR / B.4 / duplicates ARE normative. Report tooling/script defects (validator logic errors, blind spots, namespace bugs) separately from model findings; they are not model violations and must not be counted as such.

## 3. Deterministic vs semantic

- Deterministic (normative only): `../scripts/validate_model.py` (direct vs B.5, duplicate identity, impact; it derives ordered 2-step DR/PDR chains and PDR12 but not 3+ step transitive closure — recompute 3+ step chains independently from `derivation.json`; `../scripts/verify_production.py` covers the production behavior), `../scripts/verify_suite.py` (72/72: 35 catalog/engine cases + 17 derivation cases + 20 viewpoint evaluations, including seven B.4 engine-chain tests; not a full integration suite of the validator), and the `archi` skill's structure/signature/diff checker (the current parser handles local tags and nested connections and detects view defects — see the pitfall below and its inspection regression guard). These are INSUFFICIENT for semantic appropriateness — that gap is exactly what semantic reasoning fills.
- Semantic reasoning (archimate, labeled interpretation): relationship type/direction/meaning appropriateness, viewpoint relevance, cross-layer coherence, semantic inconsistency, traceability representation.
Use semantic reasoning only where deterministic validation is insufficient, and say so.
- **Validator output reliability:** Before consuming a validator's derived-relationship array or view counts, check its logic. The historical co-target loop could report explicit relationships as derived and miss true chains; the current implementation uses ordered pairs with opposing rules and adds PDR12, but still lacks 3+ step transitive closure. Historical namespace filtering reported zero view objects/connections; the current parser reads nested `<sourceConnection>` elements. `../scripts/verify_production.py` and the `archi` skill's inspection regression test guard these behaviors. Recompute or use a local-tag parser, and re-run the production regressions after any parser/closure edit. (Why: the tool's input/filtering, not the model, is the source of the discrepancy.)

## 4. Procedure (Pass 0-5)

- Pass 0 — Scope & responsibility: fix model scope, layers, viewpoints; confirm ownership per §1; assume an approved input; do not re-litigate intent (elicitation) or technical fidelity (archi).
- Pass 1 — Deterministic normative pass: use the validator that matches the artifact — `../scripts/validate_model.py` for a saved `.archimate` (direct vs B.5, duplicates, derivations, rule support; it does not read JSON manifests), or the elicitation skill's `validate_manifest` for a pre-realization manifest. Add `../scripts/verify_suite.py` for rules and the `archi` skill's structure/diff checker. Hits = normative violations (invalid) / duplicates / dangling.
- Pass 2 — Architectural coherence (semantic, labeled): per relationship, is type/direction/meaning appropriate to the concepts and approved intent? Viewpoint relevance? Cross-layer coherence (motivation->strategy->core->I&M realization)? Traceability present as graph edges vs only text/properties?
- Pass 3 — Connectivity/completeness heuristics (labeled): connectivity, isolated nodes, orphan relationships, degree balance. -> quality warnings (valid but noteworthy).
- Pass 4 — Regression cases + counterexamples (§5-6): known defects flagged with correct classification; known-valid constructs NOT flagged (anti-overrestriction).
- Pass 5 — Report: classify each finding; separate normative (deterministic evidence) vs architectural judgment (interpretation) vs improvement; never upgrade a warning to a violation or a judgment to deterministic proof.

## 5. Regression cases (must be flagged with correct classification)

- Case A — Isolated element (AI News Bulletin: goal G3, "Understand what is under the hood, without excessive technical depth," has no incoming/outgoing relationships). Expected: **quality warning** (connectivity heuristic), NOT a normative violation. The model is valid; a goal may legitimately be unelaborated at the motivation layer pending downstream. The warning must not become a violation. If the isolation is clearly unintended/unelaborated relative to scope, still a warning/improvement, not a normative defect. TC-A generalizes to disconnected components of any size, not only a single isolated element; the classification remains a quality warning, not a violation.
- Case B — Semantically inconsistent C2->G5 Realization (AI News Bulletin r22: Constraint "Audio consumable while walking" -> Goal "Serve visual learners through a reading edition"). Expected: **architectural defect** (semantic inconsistency), NOT a normative violation. Deterministic B.5 validation PASSES because Constraint is a Requirement subtype and Realization->Goal is permitted (Example 19) — so this is invisible to normative checks and requires semantic reasoning. It is not a B.5 violation. TC-B generalizes to any permitted-but-intent-inconsistent relationship; the specific pair is illustrative, and other allowed combinations that do not fit the concepts require the same semantic review.
- Case C — Missing graph representation of R3 traceability (AI News Bulletin: R3 "Audio edition..." traces to "Realises P4; serves D3"; R3->P4 exists as r19 Realization, but R3->D3 is not a graph relationship — only text/properties). Expected: **improvement opportunity** (representation gap — traceability documented but not graph-navigable), NOT a normative violation. Whether a permitted relationship exists for Requirement->Driver serving must be checked deterministically (B.5); if none exists, it is a representation limitation, not a fixable defect. Distinguish "traceability not graphified" (improvement/limitation) from "traceability claim is false" (would be a defect if the claim is wrong).
- Case D — Potential semantic mismatch in Principle→Outcome Realization (AI News Bulletin r13/r14: P1→O1 and P2→O1 Realization, but the rationale says the principles 'underpin' the outcome, while r15 P4→O5 uses 'realises'). Expected: **quality warning / possible architectural defect pending intent confirmation**, NOT a B.5 violation. Deterministic B.5 validation PASSES because Principle→Outcome permits Association, Influence, and Realization. If 'underpins' is the intent, Association/Influence may be more appropriate; if Realization is intended, document why. The specific pair is illustrative; the same review applies to any permitted-but-intent-inconsistent relationship. No definitive defect until intent is confirmed.

## 6. Valid counterexamples (must NOT be flagged as defects/violations — anti-overrestriction)

- Constraint->Goal Realization (e.g., C1->G1) is VALID per Example 19 (Constraint as a Requirement subtype). Do not flag all Constraint->Goal as inconsistent.
- Isolated/terminal elements (e.g., a goal with no outgoing yet) are VALID -> warning at most, never a defect.
- Stakeholder<->Driver Association (r1-r4) is VALID (general "concerned with").
- Meaning<->Principle / Meaning<->Stakeholder Association (r25/r26) is VALID (meaning associated with any concept; stakeholder associated to a meaning per spec).
- Outcome->Outcome Influence (r27/r28) is VALID.
- Value<->Stakeholder Association (r23/r24) is VALID.
- A requirement with no realization yet is VALID (not every requirement must realize a principle).

## 7. Layered applicability

The procedure is layer-agnostic: relationship semantic appropriateness is judged per element types in context (B.5 gives syntactic permission; semantic appropriateness needs context/domain reasoning in any layer). Cross-layer coherence and viewpoint relevance are checked identically in motivation, strategy, business, application, technology, physical, and I&M layers and in basic/motivation/strategy/I&M viewpoints. The AI News Bulletin cases happen to be motivation-layer; they generalize (e.g., a semantically mismatched cross-layer realization, or an isolated lower-layer element, are the same pattern).

## 8. Reproducible test definitions (for execution; see §9)

| ID | Construct | Deterministic check | Expected classification | Must-not-flag (counterexample) |
|----|-----------|--------------------|-----------------------|-------------------------------|
| TC-A | Isolated valid goal (G3 pattern) | validate_model.py: no violation; connectivity heuristic | quality warning | Isolated terminal goal that is intended -> still warning, not defect |
| TC-B | C2->G5 Realization (permitted but mismatched) | B.5 PASSES; semantic review | architectural defect (interpretation) | — (this is a true defect) |
| TC-C | R3->P4 present, R3->D3 only textual | B.5 for Requirement->Driver serving; presence check | improvement opportunity or representation limitation (no permitted type) | If a permitted type exists and is used -> no finding |
| TC-D | P1→O1 Realization with 'underpins' rationale (r13/r14 pattern; r15 uses 'realises') | B.5 permits Principle→Outcome; semantic review | quality warning / possible architectural defect pending intent | — (potential defect; confirm intent) |
| TC-Cx | Valid Constraint->Goal (C1->G1) | B.5 permits; Example 19 | no finding | Must not flag as defect |
| TC-R1 | Stakeholder<->Driver Association | B.5 permits | no finding | Must not flag |
| TC-R2 | Meaning<->Principle/Stakeholder Association | B.5 permits | no finding | Must not flag |
| TC-R3 | Outcome->Outcome Influence | B.5 permits | no finding | Must not flag |
| TC-R4 | Value<->Stakeholder Association | B.5 permits | no finding | Must not flag |

## 9. Execution status and limitation

The test definitions above are reproducible (construct -> deterministic check -> expected classification -> counterexample).

The ACRP is executable with terminal/Python/file tools: run Pass 1 deterministically, then Pass 2-4 semantically, and record pass/fail or "not executed" for each TC. If the runtime lacks execution tools, do not claim execution or pass/fail; state that the review was reasoning-only. A SKILL.md patch is documentation-only and does not modify scripts/verify_suite.py or scripts/validate_model.py; existing suite results remain valid unless the scripts change. To validate TC-A..TC-D (including TC-R1..TC-R4), run the deterministic checks plus a semantic review per §3-§4.

Execution note: this protocol defines the checks but does not ship reusable scripts for viewpoint membership, traceability graph edges, or connectivity/components; execute those deterministically with a local parser or manually, and record the method/tool in the report. Do not treat the absence of a script as a reason to skip the check.

### Verification recipes for manifests and rendered views

**Manifest connectivity/fidelity (deterministic):**
- Build an undirected graph from manifest relationships; BFS from each unseen node to count connected components; list isolated nodes (degree 0) and orphan relationships (source/target not in the element set).
- Check degree distribution; degree-1 leaves are often legitimate terminal assessments/requirements/constraints/outcomes, not defects.
- Compare a persisted native model to the approved manifest by canonical `manifestId`: resolve internal element/relationship IDs to manifest IDs; compare element type/name/documentation/status/traceability, relationship type/source/target/rationale, and view element/relationship membership. A verifier bug (e.g. leaving diagram references as internal IDs instead of resolving them to manifest IDs) is a tooling finding, not a model violation.
- Record the parser/tool and its version; the ACRP does not ship these scripts, so the method must be explicit.

**Rendered-view verification when visual inspection is unavailable:**
- Confirm the report entry point exists and each expected view has a rendered image.
- Check PNG validity, dimensions, and non-blank pixel/color counts (e.g. with PIL); a blank or placeholder image is a defect.
- When a vision model is unavailable, extract labels with an installed OCR engine (e.g. Tesseract) and check for expected element/relationship text; record the OCR method and its limitations (diagram OCR is noisy, so absence of a label is a warning, not proof of absence).
- Do not claim visual eyeballing or a visual-review verdict that you did not perform; state the deterministic checks and their limits.

## 10. Report template

For each finding: ID | element/relationship | category (normative violation / architectural defect / quality warning / improvement opportunity) | deterministic evidence (if normative) or explicit "interpretation" (if semantic) | rationale citing the spec rule or the absence thereof | recommended action (with owner: elicitation / archimate / archi as appropriate). Never label an interpretation as deterministic; never label a heuristic as normative. For a tooling/script defect, use a separate row labeled "tooling gap" with the script/command and observed output; do not classify it as a model violation or count it as a model finding.