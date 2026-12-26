# Motivation Elicitation Protocol

## Table of Contents

1. [Purpose and scope](#purpose-and-scope)
2. [Activation and selection criteria](#activation-and-selection-criteria)
3. [Required and optional inputs](#required-and-optional-inputs)
4. [Relevant stakeholders and concerns](#relevant-stakeholders-and-concerns)
5. [Applicable ArchiMate concepts and relationships](#applicable-archimate-concepts-and-relationships)
6. [Applicable viewpoints](#applicable-viewpoints)
7. [Adaptive questioning techniques](#adaptive-questioning-techniques)
8. [Mandatory Clarify tool usage](#mandatory-clarify-tool-usage)
9. [Knowledge sufficiency criteria](#knowledge-sufficiency-criteria)
10. [Architectural synthesis procedures](#architectural-synthesis-procedures)
11. [Modelling procedures](#modelling-procedures)
12. [Semantic validation criteria](#semantic-validation-criteria)
13. [Human approval criteria](#human-approval-criteria)
14. [Expected outputs](#expected-outputs)
15. [Boundaries and handoff conditions](#boundaries-and-handoff-conditions)
16. [Source coverage matrix](#source-coverage-matrix)
17. [Limitations](#limitations)

## Purpose and scope

The Motivation Elicitation protocol transforms an initial, potentially ambiguous idea into a coherent, stakeholder-validated ArchiMate Motivation Model. It discovers the **why** behind an initiative: why it should exist, what problem or opportunity justifies it, who it matters to, what success looks like, what principles bound it, and what value it creates.

**In scope:** initial idea and intent; mission and vision (documented, not modelled as native elements); stakeholders; drivers and concerns; assessments; goals; outcomes; principles; meaning; value; explicitly identified requirements and constraints.

**Out of scope:** solution design, technology selection, application/component design, infrastructure decisions, implementation planning, exhaustive requirements engineering. Requirements and constraints are captured only as explicitly identified by the stakeholder or as direct logical consequences of approved motivation; they are handed to the Requirements Elicitation protocol when deeper analysis is needed.

## Activation and selection criteria

**Activate when:**

- An initial idea or intent exists and the architectural motivation behind it is incomplete, ambiguous, or not stakeholder-validated.
- The missing knowledge concerns motivation elements: stakeholders, drivers, goals, outcomes, principles, value, constraints.
- An approved Motivation Model exists but a material change requires re-elicitation of part of it.

**Do not activate when:**

- The motivation knowledge already exists in approved form — reuse it.
- The gap concerns capabilities, value streams, business processes, application services, technology infrastructure, or work packages — select the corresponding protocol (Strategy, Business, Application, Technology, Implementation & Migration); report the limitation if that protocol is unimplemented.

## Required and optional inputs

**Required inputs:**

- An initial idea, intent, problem statement, or opportunity description from the stakeholder (free form, no ArchiMate knowledge assumed).
- A human stakeholder reachable through the native Clarify tool.

**Optional inputs:**

- Existing approved model elements, relationships, views, or documents to reuse (prevents duplicate questioning).
- Known stakeholders or stakeholder representatives.
- Previously recorded assumptions, decisions, or constraints relevant to the idea.

**No input is ever required in ArchiMate terminology.** The agent translates stakeholder language into ArchiMate concepts during synthesis.

## Relevant stakeholders and concerns

Stakeholders are roles of individuals, teams, or organizations with interests in the effects of the architecture (ArchiMate 3.1 §6.2.1). Typical motivation stakeholders: initiative sponsors, beneficiaries, end users, regulators, business and enterprise architects, compliance officers.

A driver associated with a stakeholder is that stakeholder's "concern" (ArchiMate 3.1 §6.2.2). Elicitation must identify: who benefits, who influences or is affected, which concerns may conflict, and whose approval binds the model.

## Applicable ArchiMate concepts and relationships

### Concepts (ArchiMate 3.1, Chapter 6)

| Concept | Meaning (spec §6) | Model when... |
|---|---|---|
| Stakeholder | Role of an individual, team, or organization representing interests in the effects of the architecture | A person/group with material concerns is identified |
| Driver | External or internal condition motivating the organization to define goals and implement change | A condition motivating the initiative is named |
| Assessment | Result of an analysis of the state of affairs with respect to a driver (SWOT-style: strengths, weaknesses, opportunities, threats) | An analysis result or stated problem evidence exists |
| Goal | High-level statement of intent, direction, or desired end state | A desired state or direction is expressed |
| Outcome | End result, tangible and possibly time-related | A measurable end result is named |
| Principle | Statement of intent defining a general property applying to any system in a context | A guiding rule or trade-off preference is named |
| Requirement | Statement of need defining a property of a specific system in the architecture | A stakeholder-imposed property is stated |
| Constraint | Factor limiting the realization of goals | A restriction on operation or realization is named |
| Meaning | Interpretation of an architecture concept in a context | Stakeholders attach different interpretations to the same concept |
| Value | Relative worth, utility, or importance of a concept | Worth or utility for a party is expressed |

**Mission and vision are not native ArchiMate element types.** Do not create `Mission` or `Vision` elements (the ArchiMate 3.1 motivation element list contains no such type). Document mission and vision as Markdown strategic documents; model their operational consequences as Goals, Drivers, Principles, Outcomes, Requirements, or Constraints. If a stakeholder-created specialization is genuinely needed, propose it explicitly and justify it rather than inventing a native type.

### Permitted relationships (motivation scope)

Relationships below are drawn from ArchiMate 3.1 §6.2–6.6, Examples 18–20, and §6.6 "Relationships with Core Elements"; direction is source → target. Cross-check against Appendix B relationship tables before production use of any relationship not exercised here.

| Source | Relationship | Target | Basis |
|---|---|---|---|
| Stakeholder | Association | Driver | Stakeholder concerned with driver (§6.2.2, Example 18) |
| Driver | Aggregation / Composition | Driver | Driver composed of other drivers (Example 18) |
| Driver | Association | Assessment | Assessment associated with driver (Example 18) |
| Assessment | Influence | Assessment | Assessments influence each other positively/negatively (Example 18) |
| Driver | Influence | Goal | Driver motivates goals (§6.2.3, §6.3) |
| Goal | Aggregation | Goal | Goal decomposed into sub-goals (§6.3.1, C.2.2) |
| Outcome | Realization | Goal | Outcome realises goal (Example 19: “goal … is realised by the outcome”) |
| Outcome | Influence | Outcome | Outcome influences another outcome (Example 19) |
| Principle | Realization | Outcome | Principle realises outcome (Example 19: “outcomes are realised by principles”) |
| Requirement | Realization | Principle | Requirement realises principle (Example 19: “principles are realised by requirements”) |
| Requirement | Realization | Goal | Requirement realises goal (§6.3.4) |
| Constraint | Realization | Principle | Constraint realises principle (Example 19) |
| Constraint | Realization | Goal | Constraint bounds realisation of a goal |
| Business actor / role / collaboration | Assignment | Stakeholder | Operational position holder is also a stakeholder (§6.6) |
| Stakeholder | Association | Meaning / Value | Meaning or value specific to a stakeholder (§6.4) |
| Meaning / Value | Association | any concept | Meaning and value associated with concepts (§6.6, §6.4) |
| Same type | Composition / Aggregation / Specialization | Same type | Generic same-element relationships (§3.4 metamodel note) |

Do not use generic `Association` where a precise permitted relationship applies; do not create relationships merely to populate a viewpoint.

> **Pitfall — relationship direction is counter-intuitive.** ArchiMate 3.1 Example 19 states that a goal "is realised by" an outcome, outcomes "are realised by" principles, and principles "are realised by" requirements or constraints. Direction is therefore **realiser → realised**: Outcome → Goal, Principle → Outcome, Requirement → Principle, Constraint → Goal/Principle. Never infer direction from the English phrase "realises"; check the permitted set in this table before creating any Realization relationship.

## Applicable viewpoints

Reuse the current ArchiMate baseline viewpoint catalogue via `archimate` (3.2; the 3.1 catalogue is historical, with the C.2.x sections unchanged in the relevant parts). Select by stakeholder concern:

- **Stakeholder Viewpoint** — stakeholders, business managers, enterprise and ICT architects, business analysts, requirements managers. Concern: architecture mission and strategy, motivation. Elements: Stakeholder, Driver, Assessment, Goal, Outcome. Use to surface who cares and what motivates them.
- **Motivation Viewpoint** — enterprise and ICT architects, business analysts, requirements managers. Concern: architecture strategy and tactics, motivation. Elements: Stakeholder, Driver, Assessment, Goal, Principle, Requirement, Constraint, Outcome, Value, Meaning. Use for a complete or partial motivation overview and for approval walkthroughs.
- **Goal Realization Viewpoint** — stakeholders, business managers, enterprise and ICT architects, business analysts, requirements managers. Concern: architecture mission, strategy and tactics, motivation. Elements: Goal, Principle, Requirement, Constraint, Outcome. Use to validate goal refinement (aggregation into sub-goals, realization into requirements/constraints).
- **Requirements Realization Viewpoint** — enterprise and ICT architects, business analysts, requirements managers. Concern: architecture strategy and tactics, motivation. Elements: Goal, Principle, Requirement/constraint, Outcome, Value, Meaning, core elements, Course of action, Resource, Capability, Value stream. Use when requirements are handed downstream.

Views are generated from the canonical model; elements and relationships are never duplicated across views. A missing element in a view is not automatically a defect — distinguish semantic invalidity, incomplete knowledge, unresolved decisions, and intentional omission.

## Adaptive questioning techniques

Conduct a genuine multi-turn interview. Ask one focused question at a time by default; group closely related questions only when it improves the interaction. Never present a fixed questionnaire. Question type by purpose:

- **Open:** discover knowledge ("What would become possible that is difficult today?")
- **Probing:** deepen understanding ("You mentioned cost — which costs are you referring to?")
- **Reflective:** verify interpretation ("So the initiative exists because…? Did I understand correctly?")
- **Closed:** confirm facts or decisions ("Is compliance with regulation X mandatory for launch?")

Investigate the six motivation discovery dimensions dynamically, based on what is already known and what remains missing:

**Purpose and intent:** Why should the initiative exist? What problem or opportunity justifies it? What would happen if it did not exist?

**Desired future state:** What meaningful change should it achieve? What should become possible that is currently difficult or impossible? How does the desired state differ from today?

**Stakeholders and drivers:** Who benefits? Who influences or is affected? Which internal and external factors motivate the initiative? Which stakeholder concerns may conflict?

**Goals and outcomes:** What constitutes success? Which outcomes are essential vs. desirable? How will success be demonstrated?

**Principles and boundaries:** Which beliefs should guide architectural decisions? Which trade-offs are acceptable? Which boundaries must not be crossed? Which constraints are mandatory?

**Value and consequences:** What value is created, and for whom? Which undesirable consequences should be prevented? Which assumptions could undermine the value?

Techniques to apply proportionately: clarify meaning, surface assumptions, examine evidence, challenge interpretations, explore alternatives, trace causes and consequences, identify implications, resolve contradictions, distinguish stated preferences from underlying needs. Challenge premature conclusions constructively; never turn the interview into an interrogation.

Avoid: asking for information already provided; asking stakeholders to formulate ArchiMate elements; demanding that stakeholders write mission/vision/goals themselves; premature technology or solution decisions.

## Mandatory Clarify tool usage

The native Hermes Clarify tool is the **only** interaction mechanism for elicitation questions, follow-up questions, material stakeholder decisions, and explicit approval requests in this protocol. Every question is a real stakeholder interaction; answers are recorded as stakeholder statements (not confirmed facts until synthesized and validated). If Clarify is unavailable for a required interaction, report the limitation and stop — do not simulate answers.

## Knowledge sufficiency criteria

Elicitation is sufficient when all of the following hold:

1. The underlying purpose is understood (why the initiative should exist).
2. The problem or opportunity is sufficiently clear.
3. The intended future state is sufficiently understood.
4. Relevant stakeholders and their material concerns are identified.
5. Important drivers and assessments are understood.
6. Candidate goals and outcomes are coherent.
7. Success conditions are sufficiently identifiable.
8. Proposed principles provide meaningful architectural direction.
9. Material constraints and boundaries are understood.
10. Expected value and beneficiaries are identifiable.
11. Material assumptions and contradictions are resolved or explicitly recorded.
12. Sufficient knowledge exists to formulate a coherent Motivation Model.
13. The model can provide meaningful direction for subsequent architecture domains.

Distinguish essential gaps from optional detail. Do not continue questioning for exhaustive coverage; do not conclude while unresolved material uncertainties would make the proposal unreliable. When a material gap remains, return to Clarify. When sufficiency holds, proceed autonomously to synthesis.

## Architectural synthesis procedures

The agent independently formulates proposals from interview results:

1. Interpret the initial idea into a proposed problem/opportunity statement and intent.
2. Propose mission and vision statements (Markdown documents; not ArchiMate elements).
3. Identify stakeholders; propose Stakeholder elements and Assignment links from business actors where known.
4. Identify drivers and stakeholder concerns; propose Driver elements (with composition where drivers decompose) and Association links to stakeholders.
5. Identify assessments; propose Assessment elements linked to drivers; Influence links between assessments where stated.
6. Derive candidate goals from drivers and intent; propose Goal elements; Influence from drivers; Aggregation for goal decomposition.
7. Derive candidate outcomes from goals; propose Outcome elements; Realization from goals; Influence between outcomes.
8. Formulate candidate principles from stated beliefs/trade-offs; propose Principle elements; Realization from outcomes.
9. Capture explicitly stated requirements and constraints; propose Requirement/Constraint elements; Realization links.
10. Identify meaning and value per stakeholder where stated; associate with concepts and stakeholders.
11. Select semantically appropriate element types; establish only permitted, correctly directed relationships.
12. Record traceability: each model element → stakeholder input source (answer reference).
13. Distinguish confirmed knowledge, assumptions, interpretations, proposals, and decisions in the model documentation.

Never silently promote assumptions or proposed decisions into confirmed stakeholder knowledge; never invent facts to complete the model.

## Modelling procedures

1. Write one canonical Markdown document per element and per relationship (frontmatter: archimate_id, type, name, status, owner, approved, derived_from, related, document).
2. Emit a machine-readable model manifest (JSON): elements {id, type, name, documentation, properties}, relationships {id, type, source, target, rationale}.
3. Set the `document` property on each element/relationship only after its document exists; every element and relationship has exactly one canonical document.
4. Validate the manifest semantically (§12) **before generating any canonical Markdown documents or views**; re-validate after any correction before presenting to the stakeholder.
5. Generate views from the manifest for the Stakeholder, Motivation, Goal Realization, and Requirements Realization viewpoints (element selection per §6).
6. Preserve canonical element and relationship identity across views — no duplication.

**Authoritative model and intermediate artefacts.** The native `.archimate` model is the authoritative Single Source of Truth. Markdown documents, the JSON manifest, and Mermaid views are **intermediate specifications** derived from the stakeholder-approved specification — they are **not** alternative authoritative architecture models. The approved Motivation Model manifest is preserved as a versioned intermediate specification awaiting native model realization. Any native realization that introduces material semantic changes relative to the approved manifest requires renewed stakeholder approval through the native Clarify tool.

## Semantic validation criteria

Deterministic checks on the model manifest:

- Every element id is unique; every element type is one of the ten motivation element types.
- Every relationship id is unique; source and target ids exist; relationship type is a permitted type.
- Every relationship direction conforms to the permitted set in §5 (source → target).
- No generic Association where a precise relationship applies.
- Every element and relationship has a canonical document and traceability to stakeholder input.
- Every element and relationship has exactly one document; `document` property matches the repository-relative path.
- No orphan assumptions: every assumption is either resolved, recorded, or submitted to the stakeholder via Clarify.
- View element subsets match the applicable viewpoint definitions (§6).

A model that passes these checks is **structurally valid within the relationship set extracted from spec §6, §6.6, Examples 18–20 and Appendix C viewpoints**. **0 detected semantic errors ≠ demonstrated normative ArchiMate compliance.** The Appendix B.5 Relationship Tables (spec pp. 140–150) are image-based in the cached PDF and cannot be transcribed or verified against without OCR (`pdftoppm` + tesseract), for which no tooling is approved. Full normative relationship validation against Appendix B.5 is therefore a blocker, not a demonstrated result. Substantive alignment (does the motivation actually serve the intent?) is reviewed separately with the stakeholder.

## Human approval criteria

- Present the proposed Motivation Model, its rationale, material assumptions, and unresolved questions via Clarify.
- Request explicit approval bound to the specific model version.
- Record the approved scope, assumptions, and unresolved issues.
- Silence or continued participation is never approval.
- Incorporate stakeholder corrections; re-validate (§12) and re-request approval for material changes.
- Approval binds the canonical model version; `.archimate` persistence (see limitation below) is a follow-up step.

**Gate records and log provenance.** Every gate (proposed model/intent, material architectural decisions, realized artifact) needs a machine-readable record with: gate ID, approver, timestamp, bound model/manifest version, artifact SHA-256, scope, assumptions, unresolved issues, and the exact Clarify interaction that authorized it. A prose statement in a final report is not a gate record for independent review; if the record is missing, mark that gate UNVERIFIED and reconcile before treating the artifact as approved. Gate 2 needs its own record; do not borrow Gate 1's approval. The interview log must contain one record per Clarify interaction, including approval questions, and any narrative round/question count must be derived from that log. An approval timestamp must postdate the final elicitation round it approves; if it falls inside an open round or the log has fewer records than claimed, the affected approval provenance is UNVERIFIED and the approval must be re-obtained or the reconciliation documented. A passing structural check is not evidence that a gate record exists.

## Expected outputs

- Stakeholder interview record (questions, answers, interpretations, assumptions) — traceable, not the authoritative model.
- Canonical Markdown documents for every element and relationship.
- Machine-readable model manifest (elements + relationships).
- View specifications for Stakeholder, Motivation, Goal Realization, and Requirements Realization viewpoints.
- Semantic validation results.
- Explicit human approval bound to a model version.
- Identified downstream elicitation needs (without executing unimplemented protocols).

## Boundaries and handoff conditions

Hand off to another protocol when the knowledge gap concerns:

- Capabilities/resources/value streams/courses of action → Strategy Elicitation (unimplemented — report limitation).
- Needs/requirements/acceptance criteria in depth → Requirements Elicitation (unimplemented — report limitation).
- Business organization/processes/services → Business Elicitation (unimplemented).
- Application landscape → Application Elicitation (unimplemented).
- Technology infrastructure → Technology Elicitation (unimplemented).
- Work packages/plateaus/transitions → Implementation & Migration Elicitation (unimplemented).

Preserve acquired knowledge, context, and traceability across handoffs. The approved Motivation Model is the authoritative input for downstream development; it constrains but does not uniquely determine downstream decisions.

## Source coverage matrix

| Source | Edition | Relevant sections | Acquired knowledge | Status | Limitations |
|---|---|---|---|---|---|
| ArchiMate 3.1 Specification | The Open Group, C197, Nov 2019 | §3.4 metamodel, §5 relationships, §6 motivation elements, §6.6 core relationships, Appendix C viewpoints | Motivation element definitions; permitted motivation relationships; viewpoint descriptions (Stakeholder, Motivation, Goal Realization, Requirements Realization) | Locally cached full text (8350 lines) | Appendix B.5 Relationship Tables (pp. 140–150) are image-based; `pdftotext` returns no table text; allowed-combination matrix not verifiable without OCR (no tooling approved). Relationship set drawn from §6/§6.6/Examples 18–20/Appendix C only. Full normative compliance not demonstrated. |
| ISO/IEC/IEEE 42010:2022 | 2022 | Stakeholders, concerns, viewpoints, views, architecture description, correspondence | Stakeholder-driven viewpoint selection; concerns drive knowledge discovery and validation | Studied via public summaries | Full standard paywalled; no compliance claim |
| ISO/IEC/IEEE 29148:2018 | 2018 | Elicitation, needs discovery, requirements analysis, validation, traceability | Interview techniques, ambiguity/conflict resolution, traceability | Studied via public summaries | Full standard paywalled; no compliance claim |
| ISO/IEC/IEEE 15288:2023 | 2023 | Stakeholder Needs and Requirements Definition Process | Needs → outcomes → engineering transition; iterative refinement | Studied via public summaries | Full standard paywalled; no compliance claim |
| IIBA guidance | Current | Stakeholder identification/analysis, elicitation and collaboration, confirmation | Stakeholder analysis, result confirmation | Public guidance | No compliance claim |
| Foundation for Critical Thinking | Current | Socratic questioning techniques | Proportionate questioning for assumptions, contradictions, alternatives | Public guidance | No compliance claim |

Distinction: normative requirements from standards are not claimed; established practices are applied proportionately; agent-specific conventions (Clarify mandate, manifest format, version-bound approval) are this skill's own.

## Limitations

- **Native CLI gap, closed by jArchi for technical operations:** The Archi CLI providers can run headless via `xvfb-run -a`, but the stock CLI has no element/relationship creation or navigation/query. jArchi 1.12 (installed, T01–T11 verified) provides `model.createElement`/`createRelationship`, navigation, views and persistence; it does **not** provide ArchiMate semantic validation — that remains `archimate`. A virtual display does not create these providers; the extension does. Realizing an approved model as a native `.archimate` file is therefore operationally supported via jArchi, but end-to-end acceptance still requires explicit human approval bound to the realized artifact and its SHA-256. The native `.archimate` model is the authoritative Single Source of Truth; Markdown/JSON/Mermaid are intermediate specifications, not alternative authoritative models. Any native realization that introduces material semantic changes relative to the approved manifest requires renewed stakeholder approval through the native Clarify tool.
- **Unimplemented protocols:** Strategy, Requirements, Business, Application, Technology, and Implementation & Migration Elicitation are planned only. Gaps in those domains are reported, not silently substituted.
- **Standards access:** ISO/IEC/IEEE 42010, 29148, 15288 full texts are paywalled; principles applied proportionately without compliance claims.
- **Clarify dependency:** if the native Clarify tool cannot support a required interaction, elicitation stops and the limitation is reported.