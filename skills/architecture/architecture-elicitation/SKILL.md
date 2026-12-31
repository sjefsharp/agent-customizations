---
name: architecture-elicitation
description: "Stakeholder elicitation into ArchiMate motivation models. Use when an initiative's intent, motivation, or stakeholder concerns are not yet coherent, complete, or stakeholder-validated."
license: MIT
compatibility: Verified on Linux.
metadata:
  version: "1.1.0"
  author: "Hermes Agent (architect profile)"
  tags: "architecture, elicitation, interview, stakeholder, archimate, motivation, validation, requirements"
  related-skills: "archimate, archi"
---

# Architecture Elicitation

## Table of Contents

1. [When to Use](#when-to-use)
2. [Responsibility separation](#responsibility-separation)
3. [Version baseline and normative authority](#version-baseline-and-normative-authority)
4. [Shared elicitation methodology](#shared-elicitation-methodology)
5. [Domain-specific protocol catalogue](#domain-specific-protocol-catalogue)
6. [Protocol selection and transition](#protocol-selection-and-transition)
7. [Mandatory Clarify tool usage](#mandatory-clarify-tool-usage)
8. [Knowledge sufficiency and interview completion](#knowledge-sufficiency-and-interview-completion)
9. [Architectural synthesis and modelling](#architectural-synthesis-and-modelling)
10. [Viewpoint-driven elicitation and validation](#viewpoint-driven-elicitation-and-validation)
11. [Human decision authority and approval](#human-decision-authority-and-approval)
12. [Source coverage and limitations](#source-coverage-and-limitations)
13. [Evaluation and automated verification](#evaluation-and-automated-verification)
14. [Related skills and responsibility boundaries](#related-skills-and-responsibility-boundaries)
15. [File map](#file-map)

## When to Use

This skill discovers, interprets, challenges, clarifies, and synthesizes stakeholder knowledge into coherent, semantically correct, traceable architecture models expressed in the ArchiMate baseline owned by `archimate` (currently 3.2; 3.1 historical).

**Activate this skill when:**

- An initial idea, intent, or problem statement exists but the architectural motivation behind it is not yet coherent, complete, or stakeholder-validated.
- Stakeholder knowledge must be discovered before any architecture model can be proposed.
- Conflicting stakeholder statements, unresolved assumptions, or unclear goals block architectural reasoning.
- An approved model exists but a material change or gap requires targeted re-elicitation.

**Do not activate this skill when:**

- The required knowledge already exists in an approved model — reuse it instead of re-interviewing.
- The gap belongs to a domain whose protocol is not yet implemented — report the limitation, do not substitute another protocol (see §5).
- No stakeholder is available for interaction — report the limitation; the Clarify tool cannot simulate stakeholder answers.

## Responsibility separation

| Skill | Responsibility | Boundaries |
|---|---|---|
| `archi` | Technical operation of the official Archi application — native CLI (headless: create/load/save/import/export model, HTML/CSV/Jasper reports) plus the jArchi extension (`script.runScript`) which provides element/relationship creation, navigation/query, and view creation. | Never language semantics; never stakeholder interviewing. |
| `archimate` | ArchiMate language semantics, relationship selection, derivation rules, viewpoints, semantic modelling, validation against the ArchiMate specification (current baseline owned by `archimate`: 3.2; 3.1 historical). | Never stakeholder discovery; never interviews; never approval requests. |
| `architecture-elicitation` | Stakeholder knowledge discovery, adaptive interviewing via the native Clarify tool, architectural synthesis, human validation and approval. | Never technical Archi operations; never standalone language semantics. |

The three skills complement each other: elicitation produces stakeholder-validated knowledge; `archimate` interprets it semantically; `archi` persists it technically. Do not duplicate responsibilities across skills.

## Version baseline and normative authority

The ArchiMate version baseline and normative-verification status are owned by the `archimate` skill (currently ArchiMate 3.2; the 3.1 specification is historical). This skill does not independently assert a semantic baseline or normative-verification status; where it references ArchiMate semantics, it means the version and rules defined by `archimate`. For the current baseline, relationship matrix and derivation rules, consult `archimate`.

## Shared elicitation methodology

One shared methodology drives every protocol:

1. **Analyze context first.** Inspect available architectural knowledge, existing model elements, relationships, and approved documents before asking anything. Reuse confirmed knowledge; never ask the stakeholder to repeat it.
2. **Identify gaps.** Distinguish confirmed facts, stakeholder statements, assumptions, interpretations, proposals, decisions, unresolved questions, and approvals.
3. **Select the protocol.** Match the gap to a domain-specific protocol (§4, §5).
4. **Interview adaptively.** Use the native Clarify tool, one focused question at a time by default. Open questions discover; probing questions deepen; reflective questions verify interpretations; closed questions confirm facts or decisions. Adapt each question to previous answers. Investigate underlying motivations, concerns, assumptions, contradictions, and unintended consequences.
5. **Synthesize autonomously.** Propose mission/vision, goals, outcomes, principles, elements, and relationships. Do not ask stakeholders to formulate ArchiMate elements.
6. **Validate semantics before generating artefacts.** Check element types, relationship types, direction, and traceability against the ArchiMate specification as defined by `archimate` (current baseline 3.2; 3.1 historical). Validate the manifest before generating canonical Markdown documents or views; do not generate from an invalid manifest.
7. **Obtain explicit approval.** Bind approval to a specific model version via Clarify (§10).

Socratic questioning is applied proportionately — interviews are not philosophical interrogations. Depth is driven by knowledge gaps, not by a questionnaire length. See `references/motivation-elicitation.md` for the fully worked protocol contract, which is the template for future protocols.

## Domain-specific protocol catalogue

Seven operational elicitation domains are distinguished. They are **not** seven ArchiMate layers.

| # | Protocol | Responsibility | Boundary | Status |
|---|---|---|---|---|
| 1 | Motivation Elicitation | Idea, intent, mission, vision, stakeholders, drivers, assessments, goals, outcomes, principles, meaning, value, requirements, constraints | Why the initiative exists and what value it creates; no solution design | Implemented (`references/motivation-elicitation.md`) |
| 2 | Strategy Elicitation | Capabilities, resources, value streams, courses of action | Strategic direction; downstream of motivation | Planned |
| 3 | Requirements Elicitation | Stakeholder needs, requirements, constraints, acceptance criteria, traceability | Formal needs; downstream of motivation | Planned |
| 4 | Business Elicitation | Business actors, roles, processes, functions, services, interactions, business objects | Operational organization | Planned |
| 5 | Application Elicitation | Application responsibilities, components, services, interfaces, interactions, data objects | Application landscape | Planned |
| 6 | Technology Elicitation | Technology and physical architecture, infrastructure, nodes, devices, networks, technology services | Infrastructure | Planned |
| 7 | Implementation and Migration Elicitation | Work packages, deliverables, implementation events, plateaus, gaps, architectural transitions | Change path and timing | Planned |

Planned protocols are explicitly **not** implemented. Do not create placeholder files for them, do not present them as operational, and do not silently substitute them with Motivation Elicitation. Future protocols reuse this shared methodology without duplicating it.

## Protocol selection and transition

Selection criteria (evaluate all before interviewing):

- Current architectural objective (what knowledge is missing).
- Applicable ArchiMate layer, aspect, or stakeholder concern.
- Available architectural knowledge and existing model elements.
- Relevant viewpoints and their element scope.
- Unresolved assumptions, decisions, and contradictions.
- Dependencies on other architecture domains.

Deterministic selection examples:

| When the missing knowledge concerns... | Select protocol |
|---|---|
| Why an initiative exists: intent, stakeholders, drivers, goals, principles, value | Motivation Elicitation |
| Capabilities, resources, value streams, courses of action | Strategy Elicitation (planned) |
| Stakeholder needs, requirements, acceptance criteria | Requirements Elicitation (planned) |
| Business actors, roles, processes, services | Business Elicitation (planned) |
| Application components, services, interfaces, data objects | Application Elicitation (planned) |
| Technology nodes, devices, networks, infrastructure | Technology Elicitation (planned) |
| Work packages, deliverables, plateaus, gaps, transitions | Implementation and Migration Elicitation (planned) |

**Transition rules:** when a gap belongs to another domain, (1) identify the appropriate protocol, (2) decide whether a transition is necessary, (3) preserve previously acquired knowledge and traceability, (4) apply the relevant protocol when available, (5) otherwise report the unimplemented-protocol limitation. Never silently substitute an unrelated protocol.

## Mandatory Clarify tool usage

The native Hermes Clarify tool is the **required** interaction mechanism for:

- All interactive elicitation questions and follow-up questions.
- All material stakeholder decisions.
- All explicit approval requests (draft model, assumptions, corrections, renewed approval).

Do not substitute conversational responses, static questionnaires, or simulated stakeholder answers for Clarify tool interactions. Ask one focused question at a time by default; group closely related questions only when it improves the interaction. If Clarify cannot support a required interaction, report the limitation — do not switch mechanisms silently.

## Knowledge sufficiency and interview completion

An interview is complete when domain-specific sufficiency criteria are met, not when a questionnaire is finished. For Motivation Elicitation, sufficiency requires:

- Purpose, problem or opportunity, and intended future state understood.
- Relevant stakeholders and material concerns identified.
- Drivers and assessments understood; conflicting concerns surfaced.
- Candidate goals and outcomes coherent; success conditions identifiable.
- Proposed principles provide architectural direction; trade-offs and mandatory constraints known.
- Expected value and beneficiaries identifiable.
- Material assumptions and contradictions resolved or explicitly recorded.
- Enough knowledge for a coherent Motivation Model that can direct subsequent domains.

Distinguish essential gaps from optional detail; do not pursue exhaustive coverage. When a material gap remains, return to Clarify.

## Architectural synthesis and modelling

The agent independently formulates proposals (mission, vision, goals, outcomes, principles, elements, relationships) from interview results. Stakeholders are asked only for knowledge, clarification, decisions, or approval — never to author formal architecture elements.

- Element types and relationship semantics come from `archimate` (current normative baseline; see `archimate`).
- Technical persistence comes from `archi` (official Archi headless CLI).
- Elicitation, synthesis, and approval come from this skill.

**Realization path (verified):** Generate canonical documents deterministically from the validated manifest (`references/manifest-to-docs.md`); the native Archi CLI alone has no element/relationship creation or navigation/query provider, but the installed jArchi 1.12 extension (`script.runScript`, registered via the `archi` skill §9a) closes that gap: `model.createElement`/`model.createRelationship` create content, `$(element).inRels()`/`.outRels()` navigate, and `view.add(rel, srcObj, tgtObj)` creates diagram connections — all verified headless under `xvfb-run -a`. Realizing an approved Motivation Model as a native `.archimate` file is therefore operationally supported: generate the realization script deterministically from the approved manifest, run it via jArchi, then validate semantically with the `archimate` skill's validator against the B.5 matrix and persist via `--saveModel`. ArchiMate semantic validation remains the `archimate` skill's responsibility — jArchi operations do not establish semantic correctness. Human approval via Clarify is still required before the realized model is treated as approved (a declined/unanswered/timed-out Clarify never authorizes the model).

The native `.archimate` model is the authoritative Single Source of Truth. Markdown documents, the JSON manifest, and Mermaid views are **intermediate specifications** derived from the stakeholder-approved specification — they are **not** alternative authoritative architecture models. The approved Motivation Model manifest (any manifest ID/version) is preserved as a versioned intermediate specification awaiting native model realization. Any native realization that introduces material semantic changes relative to the approved manifest requires renewed stakeholder approval through the native Clarify tool.

### Pitfalls

- **Relationship direction (realiser → realised):** ArchiMate 3.1 motivation Example 19 states that goals are realised by outcomes, outcomes by principles, and principles by requirements/constraints. Direction is therefore *realiser → realised* — Outcome → Goal, Principle → Outcome, Requirement → Principle, Constraint → Goal/Principle — the reverse of a naive reading. Always check direction against the permitted set before creating a relationship; an inverted Realization fails semantic validation.
- **Validate before generating:** Validate the model manifest (element types, relationship types, direction, unique ids, documents, traceability) before generating any canonical Markdown documents or views. A direction error caught at manifest stage costs one fix; caught after document generation it requires regenerating every affected document.

## Viewpoint-driven elicitation and validation

Reuse the current ArchiMate baseline viewpoint catalogue via `archimate` (3.2; the 3.1 catalogue is historical, with the C.2.x sections unchanged in the relevant parts). Motivation-relevant viewpoints:

- **Stakeholder Viewpoint** — stakeholders, business managers, enterprise and ICT architects, business analysts, requirements managers; concern: architecture mission and strategy, motivation; elements: Stakeholder, Driver, Assessment, Goal, Outcome.
- **Motivation Viewpoint** — complete or partial overview of the motivation aspect; elements: Stakeholder, Driver, Assessment, Goal, Principle, Requirement, Constraint, Outcome, Value, Meaning.
- **Goal Realization Viewpoint** — goal refinement into sub-goals (aggregation) and into requirements/constraints (realization); elements: Goal, Principle, Requirement, Constraint, Outcome.
- **Requirements Realization Viewpoint** — requirements realized by core elements; elements include Goal, Principle, Requirement/constraint, Outcome, Value, Meaning, core elements, Course of action, Resource, Capability, Value stream.

Use viewpoints to find missing knowledge, inconsistencies, and traceability gaps, and to communicate intent for approval. A missing element in a view is not automatically a defect: distinguish semantic invalidity, incomplete knowledge, unresolved decisions, and intentional omission. Views are generated from the canonical model; elements and relationships are never duplicated across views.

## Human decision authority and approval

- The agent owns analysis, synthesis, and proposals; the stakeholder owns intent, decisions, and approval.
- Use Clarify for material decisions requiring human intervention.
- Bind approval to the specific accepted model version; record scope, assumptions, and unresolved issues.
- Silence or continued participation is never approval. Never mark a model approved without explicit human confirmation.
- Material changes to approved intent require renewed approval.

### Approval gate sequence (three gates)

Use three explicit Clarify gates for a realization run; do not collapse them into one approval:

1. **Gate 1 — proposed model / intent.** Present the proposed Motivation Model, its rationale, material assumptions, and unresolved questions; request explicit approval bound to a specific manifest version. Record the approved scope, assumptions, and unresolved issues.
2. **Gate 2 — material architectural decisions.** After normative validation and architectural coherence review, before realization, present the decisions that change structure or semantics (goal hierarchy, principle/requirement/constraint realization, stakeholder/scope boundaries, deliberate omissions) and request explicit approval. If validation/coherence requires material changes, re-validate and re-request approval; do not realize on an unapproved change.
3. **Gate 3 — realized artifact.** After native realization and read-only reopen verification, present the persisted model, views, and report; request final approval bound to the artifact/manifest version and its SHA-256.

Rules: a declined, unanswered, or timed-out Clarify never authorizes; silence is never approval; any material semantic change after an approval requires renewed approval through Clarify; record the approval timestamp, bound version, and artifact hash.

**Gate record requirement.** Every gate needs a machine-readable record with approver, timestamp, bound version/model SHA-256, scope, assumptions, unresolved issues, and the exact Clarify interaction that authorized it. A prose statement in a final report is not a gate record for independent review; if the record is missing, mark that gate UNVERIFIED and reconcile before treating the artifact as approved. Gate 2 (material architectural decisions) needs its own record; do not borrow Gate 1's approval for it.

**Interview-log provenance.** The interview log must contain one record per Clarify interaction, including approval questions, and the narrative's round/question count must be derived from that log, not from memory or a final report. An approval timestamp must postdate the final elicitation round it approves; if it falls inside an open round or the log has fewer records than claimed, the affected approval provenance is UNVERIFIED and the approval must be re-obtained or the reconciliation documented. A passing structural check is not evidence that a gate record exists.

## Source coverage and limitations

Studied sources: ISO/IEC/IEEE 42010:2022 (architecture description, stakeholders, concerns, viewpoints, views, correspondence), ISO/IEC/IEEE 29148:2018 (requirements engineering, elicitation, traceability), ISO/IEC/IEEE 15288:2023 (stakeholder needs and requirements definition), IIBA business analysis guidance (stakeholder analysis, elicitation, collaboration), Foundation for Critical Thinking (Socratic questioning), ArchiMate 3.1 Specification (The Open Group, C197, November 2019) cached locally — historical reference only; the current baseline and normative matrix are owned by `archimate` (3.2).

Limitations: full texts of ISO/IEC/IEEE 42010, 29148, 15288 are paywalled; applicable principles were extracted from publicly accessible summaries and applied proportionately — **no claim of standards compliance is made**. ArchiMate 3.1 Appendix B.5 Relationship Tables (spec pp. 140–150) are **image-based in the cached PDF** — `pdftotext` returns no table text, only page numbers and copyright headers; the allowed-combination letter matrix cannot be transcribed or verified against without OCR (`pdftoppm` + tesseract), for which no tooling is approved. The permitted motivation relationship set used by this skill is therefore drawn from spec §6 text, §6.6, Examples 18–20 and Appendix C viewpoints (realiser → realised direction per Example 19), expressed as a conservative permitted set. It should be re-verified against the current baseline and matrix in `archimate` before production modelling; **full normative ArchiMate compliance is not demonstrated.** Source coverage matrix lives in `references/motivation-elicitation.md`.

Xvfb enables the Archi CLI providers to run headless, but it does **not** give the CLI element/relationship creation, navigation/query, or semantic validation — none of those providers exist.

## Evaluation and automated verification

Verification script: `scripts/verify_architecture_elicitation.py` (one command: `python3 scripts/verify_architecture_elicitation.py`). It checks skill structure, link integrity, protocol catalogue completeness, Clarify mandate presence, motivation protocol contract sections, deterministic protocol selection, and a sample motivation model manifest against ArchiMate 3.1 motivation semantics. Run it twice from equivalent clean initial states; all checks must pass. Results are written as machine-readable JSON.

When the installed skill must not be modified, copy the verifier to a scratch directory and redirect its `RESULTS_PATH` before running; import `validate_manifest` from the scratch copy for arbitrary-manifest checks. The skill's own results file is not part of the skill contract.

### Four acceptance levels (kept distinct, never conflated)

| Level | What it covers | Result |
|---|---|---|
| **1. Structural verification** | Automated manifest checks: element types, relationship types/direction, unique ids, canonical documents, traceability, view element subsets resolving to manifest elements; negative fixtures all rejected. | PASS — 66/66 checks, twice from clean states. **0 detected semantic errors = structural consistency within the extracted relationship set, NOT demonstrated normative ArchiMate compliance.** |
| **2. Methodological evaluation** | Skill completeness against the Agent Skills specification and the learning scope: shared methodology, seven explicitly separated protocols, Clarify mandate, sufficiency criteria, synthesis, viewpoint guidance, approval integrity, progressive disclosure. | PASS. |
| **3. Stakeholder acceptance** | Real Clarify-driven interview (one log record per interaction, no questionnaire, no simulated answers) producing a human-approved Motivation Model, with the approval bound to a specific manifest version and reconciled against the log. | PASS only with explicit approval via Clarify and reconciled log provenance. |
| **4. End-to-end operational acceptance** | Native `.archimate` model realized and validated through the official Archi toolchain (CLI + jArchi), preserving the approved specification; material semantic changes require renewed stakeholder approval via Clarify. | Element/relationship creation and navigation/query are closed by jArchi 1.12 (installed/verified); semantic validation by `archimate` (B.5 matrix, 0 violations on the realized model). Remaining: explicit human approval via Clarify bound to the exact realized model version and SHA-256 — a declined/unanswered/timed-out Clarify is not approval. |

Interactive human acceptance (level 3) is separate from automated verification (level 1). Automated checks never substitute for human acceptance, and neither substitutes for end-to-end operational acceptance (level 4).

## Related skills and responsibility boundaries

- `ubiquitous-language` owns terminology discovery, preferred/deprecated/ambiguous
  terms, context-specific definitions, aliases, and deterministic terminology/naming
  validation. Use it when elicitation produces or changes domain vocabulary; do not
  duplicate its lifecycle/approval rules here.
- `domain-driven-design` owns bounded-context/context-map analysis and strategic/tactical
  modeling decisions. Use it when the interview must distinguish semantic boundaries from
  workflow phases/roles or when tactical modeling is in scope.
- `archimate` owns ArchiMate semantics, derivation, viewpoints, and model validation. Keep
  elicitation/motivation artifacts distinct from ArchiMate element/relationship semantics;
  apply approved terminology to typed elements through `archimate`.
- This skill owns stakeholder/domain knowledge discovery and its elicitation protocols. It
  does not own the full DDD methodology, ArchiMate semantics, or operational terminology
  lifecycle.

## File map

```
architecture-elicitation/
├── SKILL.md                       # shared methodology, protocol catalogue, selection rules
├── references/
│   ├── motivation-elicitation.md  # implemented Motivation Elicitation protocol contract
│   └── manifest-to-docs.md        # manifest -> canonical element/relationship documents
├── scripts/
│   └── verify_architecture_elicitation.py   # automated verification suite
└── tests/
    └── fixtures/                  # valid and negative model manifests used by the verifier
```

Planned protocol references (strategy-elicitation.md, requirements-elicitation.md, business-elicitation.md, application-elicitation.md, technology-elicitation.md, and implementation-migration-elicitation.md) are **not created** and are not linked, to avoid broken references to unimplemented capabilities.