---
name: archimate
description: ArchiMate semantics, derivation, viewpoints and validation.
license: MIT
compatibility: Verified on Linux.
metadata:
  version: "1.4.0"
  author: "Hermes"
  tags: "ArchiMate, Architecture, Modeling, Semantics"
  related-skills: "archi, architecture-elicitation"
---

# `archimate` — ArchiMate Language & Architectural Reasoning Skill

`archimate` is the single source of truth for ArchiMate semantics: choosing elements
and relationships by architectural meaning, deriving and restricting indirect
relationships, selecting viewpoints, and validating a model deterministically. It does
**not** operate Archi, import or export models, or run reports — `archi` owns those
technical operations — and it does **not** elicit or approve stakeholder intent;
`architecture-elicitation` owns that. Bundled scripts use the standard library only,
and the machine-readable matrix is a derivative of an official implementation
artifact, never an independent reading of the specification.

## When to Use

Activate when the task involves any of:

- Choosing or justifying an ArchiMate element or relationship type by architectural meaning.
- Determining whether a direct relationship between two element types is permitted or prohibited (B.5).
- Deriving a valid, potential, or prohibited relationship from a chain (DR/PDR rules, B.2–B.3).
- Checking a derived edge against B.4 restrictions and domain rules.
- Selecting an official example viewpoint for a stakeholder concern, or checking that a view answers it.
- Assessing cross-layer coherence and traceability across motivation → strategy → business → application → technology → physical → implementation & migration.
- Deciding whether a finding is a normative violation, an architectural defect, a quality warning, or an improvement opportunity.
- Verifying a model deterministically before reporting it as valid.

Do NOT activate for pure Archi application operation (CLI commands, GUI, import/export, reports) — `archi` owns that — or for stakeholder elicitation and approval — `architecture-elicitation` owns that. A semantic conclusion may be persisted by `archi` only after this skill advises *what* to create.

## Prerequisites

- Python 3.9+ with the standard library only; no third-party packages for `scripts/`.
- Optional for the operational probes: the Archi toolchain documented in the `archi` skill and `xvfb-run`. That work is delegated to `archi`; this skill only consumes its evidence.
- Optional: a manifest path via `--manifest` or `ARCHIMATE_MANIFEST` for full production/coherence coverage. Without one, fixture checks report SKIP, not pass.
- The authoritative text is The Open Group standard C226 (ArchiMate 3.2). Local PDFs are not redistributable and are not required to run the scripts.
- No network is needed to verify. Regenerating the matrix requires network plus a pinned commit.

## How to Run

Invoke through the `terminal` tool with the `archimate` skill directory in your current worktree as the working directory.

```bash
bash scripts/verify.sh                              # synthetic 7/7 + 15 SKIP (partial)
bash scripts/verify.sh --full --manifest <path>      # 22/22 + reproducibility
python3 scripts/verify_suite.py                      # catalog/engine/derivation/viewpoint cases
python3 scripts/validate_model.py <model.archimate>  # direct B.5, duplicates, dependency closure
python3 scripts/generate_relationship_matrix.py       # regenerate + set-equal check, exit 0 iff clean
```

With `--full`, exit 0 requires full coverage and reproducibility. The default synthetic run can also exit 0. Read its coverage status to distinguish `PARTIAL` from full coverage.

## Quick Reference

Letter codes (B.5 legend): access(a), composition(c), flow(f), aggregation(g), assignment(i), influence(n), association(o), realization(r), specialization(s), triggering(t), serving(v).

Structural: assignment, aggregation, composition, realization, specialization. Dependency: serving, access, influence, association. Dynamic: flow, triggering. Other: grouping/location (B.6).

| Aspect / Layer | Purpose | Abstraction | Key element kinds |
|---|---|---|---|
| Motivation | intent, direction, outcomes, boundaries | high | Stakeholder, Driver, Goal, Outcome, Principle, Requirement, Constraint, Meaning, Value, Assessment |
| Strategy | translate motivation into strategic direction | high | Resource, Capability, Value stream, Course of action |
| Business | organisational responsibility and value delivery | mid | actor/role/collaboration, process/function/interaction/service/event, object, contract, representation, product |
| Application | application services, interfaces, data | mid | component/collaboration, function/interaction/process/service, interface, data object, artifact |
| Technology | infrastructure and execution environment | low | node, device, system software, network, path, technology service/process/function/interaction/event, artifact |
| Physical | equipment, facilities, materials, distribution | low | equipment, facility, material, distribution network, path, node/device |
| Implementation & Migration | programmes, projects, plateaus, gaps, transitions | time-based | work package, deliverable, implementation event, plateau, gap |

Derivation families: **DR1–DR8** are certain (valid); **PDR1–PDR11** are potential (modeler decides); **PDR12 (grouping)** is new in 3.2. B.4 restrictions: domains are Motivation, Strategy, Core, and Implementation & Migration; no derivation through a distinct third domain; access derivations target passive structure; passive-structure sources allow only realization/influence; grouping exemptions apply; location counts as core.

Viewpoints: 13 basic, 4 motivation, 5 strategy, 3 implementation & migration — 25 official example viewpoints.

### Reference index (load on demand with `skill_view`, file_path="references/<file>")

- `references/metamodel.md` — generic metamodel and the complete element/relationship inventory (Ch. 4).
- `references/elements.md` — element semantics and selection guidance by layer, cross-cutting elements, common semantic errors.
- `references/relationships.md` — relationship type definitions, directionality, cross-layer rules, B.5 reading notes.
- `references/relationship_tables.json` — machine-readable allowed-combination matrix (3,844 entries; official Archi export).
- `references/derivation.json` — machine-readable DR/PDR rules and B.4 restrictions.
- `references/b5_reconciliation.json` — saved C226 B.5 vs implementation reconciliation (720/720 under the transposed orientation).
- `references/spec-baseline.md` — normative baseline correction, version selection, artifact provenance, coverage tiers and their limits.
- `references/viewpoints.md` — all 25 official viewpoints with stakeholders, concerns, and selection guidance.
- `references/architectural-coherence.md` — the ACRP: responsibility boundary, classification, Pass 0–5, regression cases, valid counterexamples.
- `references/version_differences.md` — 3.1 vs 3.2 diff, known gaps, E.3 changes, compatibility notes.
- `references/spec-verification.md` — procedure to re-verify or update normative rules against an authoritative PDF, including B.5 matrix extraction.
- `assets/reference_architecture.md` — worked reference architecture: elements, relationships, derivations, viewpoints, traceability.
- `assets/operational_verification.md` — verified CLI capability inventory, Open Exchange XML round-trip, and genuine gaps.
- `assets/refinement_report.md` — refinement history and cross-skill audit addendum.
- `assets/final_report.md` — consolidated completion report with acceptance status and limitations.

## Procedure

1. **Frame the question.** Identify the layer/aspect, the stakeholder concern, and whether the task is semantic (this skill), technical (`archi`), or elicitation (`architecture-elicitation`). Do not mix verdicts across domains.
2. **Select by meaning, not shape.** Use `references/elements.md` for distinctions (actor vs role vs collaboration; process vs function vs service; behaviour vs structure; motivation vs strategy; implementation & migration states). Prefer native concepts; specialize only with documented parent and inheritance.
3. **Check the direct relationship.** Resolve both endpoints to canonical types, then consult `references/relationship_tables.json` for the permitted combination and direction. Syntactic validity is not semantic appropriateness.
4. **Derive only what the rules allow.** For an indirect edge, walk the chain in order, apply the matching DR/PDR rule from `references/derivation.json`, and record the rule ID, the two source relationships, and the endpoints. Use the strongest applicable rule; weaker wins in a chain. Do not present a potential derivation as guaranteed validity.
5. **Apply B.4 restrictions.** Check domains, the distinct-third-domain prohibition, passive-structure access/source limits, and grouping/location exemptions using the three-element provenance chain, not the derived edge.
6. **Choose the viewpoint.** Map the stakeholder concern to an official example viewpoint in `references/viewpoints.md`. Assign the viewpoint explicitly; never duplicate a canonical element to serve another view.
7. **Validate deterministically, then reason.** Run `scripts/verify_suite.py` and, on a real model, `scripts/validate_model.py`. Keep normative results separate from architectural judgement; label the latter as interpretation.
8. **Review coherence** with `references/architectural-coherence.md` (Pass 0–5). Classify every finding using the four categories in that file; never upgrade a warning to a violation or a judgement to deterministic proof.
9. **Report with explicit scope.** State which checks ran, which were skipped, and which claims are implementation-derived rather than independently verified. Record the manifest status if fixture checks were skipped.

## Pitfalls

- **Verify skill existence recursively.** Search the whole skills root for `SKILL.md`; a flat `skills/<name>/` assumption has produced false "not installed" conclusions.
- **Assert only the weakest thing proven.** Label each coverage or provenance claim with what was checked; do not upgrade a count, a subset, or an implementation-derived matrix into completeness, lossless, or independent normative verification.
- **Fix only what a correction affects.** Reuse verified evidence; do not regenerate untouched outputs or re-run unaffected tests.
- **Behind a login wall, escalate.** Ask once for a specific accessible source (PDF or URL); record what was partially obtained as partial and the remainder as blocked rather than retrying endlessly.
- **Keep every cited number in sync** with the suite, and re-run twice clean whenever the suite or a number changes. A prose count that disagrees with the suite is invisible to the suite but obvious to a diff.
- **Verify matrix orientation empirically.** The B.5 matrix is transposed (column 1 = To/target, header row = From/source). Character extraction being correct does not mean cell mapping is correct; compare both orientations against the implementation matrix. Normalize element-name casing before declaring a pair missing.
- **`page.find_tables()` only grids detectable pages.** Empty output on a text-only page is not an empty page; fall back to text or OCR with column-alignment validation. If extraction stays unreliable, retain the direct verified export rather than guessed cells.
- **Do not trust a validator's `derived_relationships` array blindly.** The production engine computes ordered two-step chains and PDR12, not transitive closure over derived relationships; for 3+ steps recompute from `references/derivation.json`.
- **Check the edge codes in any closure result.** Omitting influence from the impact set hides a downstream goal; assert that every relevant dependency code is reached.
- **A demo fixture is not the production validator.** Exercise the production script on the same input before trusting its behaviour.
- **Assert view content, not view names.** Name/count checks pass on empty or miswired diagrams; assert the element and relationship sets.
- **A docstring is not an assertion.** Read the actual checks and run a counter-example (empty or miswired view) before trusting a check.
- **Pin machine-readable artifacts to tagged releases.** `master` can change bytes without changing semantics; record the commit SHA for auditability.
- **A model-specific workaround is not a reusable rule.** Check whether an existing catalogue or protocol already covers the principle; add a script only when the gap recurs across models.
- **A passing suite is not integration acceptance.** Structural PASS does not establish semantic, visual, or human acceptance; report verification domains separately.
- **Never silently lower acceptance criteria.** If a check is skipped, say so and fail closed in CI; do not convert SKIP into PASS.

## Related skills and responsibility boundaries

- `ubiquitous-language` owns terminology lifecycle, context-specific definitions, ambiguity,
  aliases/deprecation, and deterministic terminology/naming validation. Apply approved
  terminology to typed elements; do not duplicate UL lifecycle/approval rules here.
- `domain-driven-design` owns bounded-context/context-map analysis and strategic/tactical
  domain modeling. Do not force a one-to-one mapping from DDD patterns to ArchiMate element
  types; preserve the distinction between DDD concepts and ArchiMate constructs.
- `archi` owns native technical model operations (CLI/jArchi import/export), identifiers, and
  technical model integrity; it does not own ArchiMate semantics or validation.
- `architecture-elicitation` owns stakeholder/domain knowledge discovery and elicitation
  protocols; it supplies approved terminology/decisions, not ArchiMate semantics.
- This skill owns ArchiMate semantics, derivation, viewpoints, and model validation. It does
  not own DDD methodology, terminology operations, or native CLI operations.

## Verification

Run through the `terminal` tool from the skill root.

```bash
bash scripts/verify.sh --full --manifest <path>   # full coverage + reproducibility
python3 scripts/verify_suite.py                    # semantic catalog/engine/derivation/viewpoint cases
```

What each mechanism proves:

1. **Semantic rules** — `verify_suite.py` and `verify.sh` exercise permitted/prohibited combinations, derivations (valid/potential/prohibited), B.4 restrictions via real two-step chains, and the complete viewpoint catalogue. Current result: 72/72, reproducible twice. This tests the rules **as encoded**; it is a representative subset, not full matrix coverage and not independent 3.2 verification.
2. **Model-level validation** — `validate_model.py` loads a saved `.archimate` model, checks direct relationships against the matrix, detects duplicate canonical identities, and runs dependency/impact closure over all dependency codes including influence. It derives ordered two-step chains and PDR12; it does not compute 3+ step transitive closure.
3. **Production/coherence regression** — `verify_production.py` exercises the production validator on synthetic and fixture models and asserts the regression cases (isolated goal = warning; semantically inconsistent but matrix-permitted edge = architectural defect; non-graphified traceability = representation limitation; valid counterexamples accepted). With a manifest: 22/22. Without one: 7 synthetic checks plus 15 SKIP, exit 0 — partial, not full coverage.
4. **Operational evidence** — `assets/operational_verification.md` records the verified CLI capability inventory, the Open Exchange XML round-trip (count- and type-distribution-preserving, not proven lossless), element creation via import, and the genuine remaining gaps.

Honest limits to repeat whenever the result is reported: a passing suite does not prove complete specification coverage; the matrix is an official implementation artifact, not independent normative verification; pp. 166–171 of C226 remain partially reconciled; and jArchi is not a validator. Schema validity, successful import, and a clean run establish structure and persistence — never semantic correctness. Interpretive decisions are flagged as interpretation, not verified results.