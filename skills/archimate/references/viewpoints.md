# Viewpoints — Chapter 13 Mechanism + Appendix C Authoritative Inventory (ArchiMate 3.2, C226)

> Normative source: ArchiMate 3.2 (The Open Group Standard C226, 2022/2023), Chapter 13 (Viewpoints & Viewpoints Mechanism) and Appendix C (Example Viewpoints, Tables 22–47). This document is the authoritative inventory: every example viewpoint with its stakeholders, concerns, purpose, scope and comprised elements, plus the Chapter 13 mechanism for defining/classifying/creating viewpoints. Traceable to `references/spec-verification.md` and the extracted spec text (scratch `spec32/spec.txt`).

## Table of Contents
- [Chapter 13 — The Viewpoint Mechanism](#chapter-13--the-viewpoint-mechanism)
- [C.1 Basic Viewpoints (13) — by Category](#c1-basic-viewpoints-13--by-category)
- [C.2 Motivation Viewpoints (4 detailed; 6 distinguished in intro)](#c2-motivation-viewpoints-4-detailed-6-distinguished-in-intro)
- [C.3 Strategy Viewpoints (5)](#c3-strategy-viewpoints-5)
- [C.4 Implementation and Migration Viewpoints (3)](#c4-implementation-and-migration-viewpoints-3)
- [Selection Guidance (stakeholder concern → viewpoint)](#selection-guidance-stakeholder-concern--viewpoint)
- [Source Traceability](#source-traceability)

## Chapter 13 — The Viewpoint Mechanism

A **viewpoint** is a selection of a relevant subset of the ArchiMate elements and their relationships — the representation of that part of an architecture expressed in different diagrams (Ch. 13.2; ISO/IEC 42010). A **view** is the concrete diagram(s) realizing a viewpoint (Ch. 13.4).

- **13.1 Introduction** — viewpoints structure architecture communication by stakeholder concerns.
- **13.2 Definition of a viewpoint** — a viewpoint = a relevant subset of elements + relationships, representing part of an architecture; defined per stakeholder concern. The *example viewpoints* in Appendix C are illustrative, not normative/exhaustive.
- **13.3 Classifying viewpoints** — classified by **aspect** and **layer**, and by the **direction/elements looked at** into four categories:
  1. **Composition** — internal compositions/aggregations of elements.
  2. **Support** — elements supported by other elements, typically from one layer up to an above layer.
  3. **Cooperation** — toward peer elements cooperating across aspects.
  4. **Realization** — elements that realize other elements, typically from one layer down to a below layer.
  (The spec also distinguishes "example viewpoints" vs "examples of viewpoints" and notes some viewpoints are single-layer/single-aspect while others link multiple layers/aspects.)
- **13.4 Creating the view** — a viewpoint is realized as a **view** (a diagram); the diagram has a viewpoint, a name, diagram elements (objects + connections), and is placed in a model/viewpoint structure. The viewpoint mechanism (13.4) lends itself to defining TOGAF viewpoints using ArchiMate concepts (App. D.1).
- **13.5 Example viewpoints** — the catalogue in Appendix C (Basic C.1; Motivation C.2; Strategy C.3; Implementation & Migration C.4).

**Note (source completeness):** C.2's introduction *distinguishes six* viewpoints (stakeholder, goal realization, goal contribution, principles, requirements realization, motivation) but the extracted text provides **detailed descriptions for four** (C.2.1–C.2.4); "goal contribution" and "principles" are named in the C.2 introduction list without separate detailed C.2.x sections in the extracted source. The inventory below reflects the four detailed C.2 viewpoints (matching the 25 detailed sections: 13 C.1 + 4 C.2 + 5 C.3 + 3 C.4).

## C.1 Basic Viewpoints (13) — by Category

Table 22 groups them by category (Composition/Support/Cooperation/Realization). For each, the detailed description (Tables 23–35) gives Stakeholders / Concerns / Purpose / Scope / Elements. (grouping, junction and junction can be used in every viewpoint.)

### Category: Composition
| Viewpoint | Stakeholders | Concerns | Purpose | Scope | Elements |
|---|---|---|---|---|---|
| **Organization** (C.1.1) | Enterprise, Process and Domain Architects, managers, employees, shareholders | Identification of competencies, authority, and responsibilities | Designing, deciding, informing | Single layer / Single aspect | Business actor, Business role, Business collaboration, Location, Business interface |
| **Application Structure** (C.1.2) | Application and Solution Architects | Application structure, consistency and completeness, reduction of complexity | Designing | Single layer / Multiple aspects | Application component, Application interface, Application collaboration, Data object |
| **Information Structure** (C.1.3) | Domain and Information Architects | Structure and dependencies of the used data and information, consistency, and completeness | Designing | Multiple layers / Single aspects | Business object, Representation, Data object, Artifact, Meaning |
| **Technology** (C.1.4) | Infrastructure Architects, Operational Managers | Stability, security, dependencies, costs of the infrastructure | Designing | Single layer / Multiple aspects | Location, Node, Technology collaboration, Device, System software, Technology interface, Communication network, Path, Technology process/function/interaction, Technology service, Technology event, Artifact |
| **Layered** (C.1.5) | Enterprise, Process, Application, Infrastructure, and Domain Architects | Consistency, reduction of complexity, impact of change, flexibility | Designing, deciding, informing | Multiple layers / Multiple aspects | All core elements and all relationships are permitted |
| **Physical** (C.1.6) | Infrastructure Architects, Operational Managers | Relationships and dependencies of the physical environment and how this relates to IT infrastructure | Designing | Multiple layers / Multiple aspects | Location, Node, Device, Equipment, Facility, Path, Communication network, Distribution network, Material |

### Category: Support
| Viewpoint | Stakeholders | Concerns | Purpose | Scope | Elements |
|---|---|---|---|---|---|
| **Product** (C.1.7) | Product Developers, Product Managers, Process and Domain Architects | Product development, value offered by the products of the enterprise | Designing, deciding | Multiple layers / Multiple aspects | Business actor/role/collaboration/interface, Business process/function/interaction, Business event, Business service, Business object, Product, Contract, Application component/collaboration, Application interface, Application process/function/interaction, Application event, Application service, Data object, Technology service, Artifact, Material, Value |
| **Application Usage** (C.1.8) | Enterprise, Process, and Application Architects, Operational Managers | Consistency and completeness, reduction of complexity | Designing, deciding | Multiple layers / Multiple aspects | Business actor/role/collaboration, Business process/function/interaction, Business event, Business object, Application component/collaboration, Application interface, Application process/function/interaction, Application event, Application service, Data object |
| **Technology Usage** (C.1.9) | Application, Infrastructure Architects, Operational Managers | Dependencies, performance, scalability | Designing | Multiple layers / Multiple aspects | Application component/collaboration, Application process/function/interaction, Application event, Data object, Node, Device, Technology collaboration, System software, Technology interface, Communication network, Path, Technology process/function/interaction, Technology service, Technology event, Artifact |

### Category: Cooperation
| Viewpoint | Stakeholders | Concerns | Purpose | Scope | Elements |
|---|---|---|---|---|---|
| **Business Process Cooperation** (C.1.10) | Process and Domain Architects, Operational Managers | Dependencies between business processes, consistency and completeness, responsibilities | Designing, deciding | Multiple layers / Multiple aspects | Business actor/role/collaboration, Location, Business interface, Business process/function/interaction, Business event, Business service, Business object, Representation, Application component/collaboration, Application interface, Application process/function/interaction, Application event, Application service, Data object |
| **Application Cooperation** (C.1.11) | Enterprise, Process, Application, and Domain Architects | Relationships and dependencies between applications, orchestration/choreography of services, consistency and completeness, reduction of complexity | Designing | Application layer / Multiple aspects | Location, Application component/collaboration, Application interface, Application process/function/interaction, Application event, Application service, Data object |

### Category: Realization
| Viewpoint | Stakeholders | Concerns | Purpose | Scope | Elements |
|---|---|---|---|---|---|
| **Service Realization** (C.1.12) | Process and Domain Architects, Product and Operational Managers | Added-value of business processes, consistency and completeness, responsibilities | Designing, deciding | Multiple layers / Multiple aspects | Business actor/role/collaboration/interface, Business process/function/interaction, Business event, Business service, Business object, Representation, Application component/collaboration, Application interface, Application process/function/interaction, Application event, Application service, Data object |
| **Implementation and Deployment** (C.1.13) | Application and Domain Architects | Structure of application platforms and how they relate to supporting technology | Designing, deciding | Multiple layers / Multiple aspects | Application component/collaboration, Application interface, Application process/function/interaction, Application event, Application service, Data object, System software, Technology interface, Path, Technology process/function/interaction, Technology service, Artifact |

## C.2 Motivation Viewpoints (4 detailed; 6 distinguished in intro)

C.2 distinguishes six viewpoints (stakeholder, goal realization, goal contribution, principles, requirements realization, motivation); detailed descriptions are C.2.1–C.2.4 below. All Scope = Motivation.

| Viewpoint | Stakeholders | Concerns | Purpose | Elements |
|---|---|---|---|---|
| **Stakeholder** (C.2.1) | Stakeholders, Business Managers, Enterprise and ICT Architects, Business Analysts, Requirements Managers | Architecture mission and strategy, motivation | Designing, deciding, informing | Stakeholder, Driver, Assessment, Goal, Outcome |
| **Goal Realization** (C.2.2) | Stakeholders, Business Managers, Enterprise and ICT Architects, Business Analysts, Requirements Managers | Architecture mission, strategy and tactics, motivation | Designing, deciding | Goal, Principle, Requirement, Constraint, Outcome |
| **Requirements Realization** (C.2.3) | Enterprise and ICT architects, business analysts, requirements managers | Architecture strategy and tactics, motivation | Designing, deciding, informing | Goal, Principle, Requirement/constraint, Outcome, Value, Meaning, Core element, Course of action, Resource, Capability, Value stream |
| **Motivation** (C.2.4) | Enterprise and ICT Architects, Business Analysts, Requirements Managers | Architecture strategy and tactics, motivation | Designing, deciding, informing | Stakeholder, Driver, Assessment, Goal, Principle, Requirement, Constraint, Outcome, Value, Meaning |

## C.3 Strategy Viewpoints (5)

All Scope = Strategy.

| Viewpoint | Stakeholders | Concerns | Purpose | Elements |
|---|---|---|---|---|
| **Strategy** (C.3.1) | CxOs, Business Managers, Enterprise and Business Architects | Strategy development | Designing, deciding | Course of action, Capability, Value stream, Resource, Outcome |
| **Capability Map** (C.3.2) | Business Managers, Enterprise and Business Architects | Architecture strategy and tactics, motivation | Designing, deciding | Outcome, Capability, Resource |
| **Value Stream** (C.3.3) | Business Managers, Enterprise and Business Architects | Architecture strategy and tactics, motivation | Designing, deciding | Value stream, Capability, Outcome, Stakeholder |
| **Outcome Realization** (C.3.4) | Business Managers, Enterprise and Business Architects | Business-oriented results | Designing, deciding | Capability, Value stream, Resource, Outcome, Value, Meaning, Core element |
| **Resource Map** (C.3.5) | Business Managers, Enterprise and Business Architects | Architecture strategy and tactics, motivation | Designing, deciding | Resource, Capability, Work package |

## C.4 Implementation and Migration Viewpoints (3)

| Viewpoint | Stakeholders | Concerns | Purpose | Scope | Elements |
|---|---|---|---|---|---|
| **Project** (C.4.1) | (Operational) Managers, Enterprise and ICT Architects, employees, shareholders | Architecture vision and policies, motivation | Deciding, informing | Implementation and Migration | Goal, Outcome, Work package, Implementation event, Deliverable, Business actor, Business role |
| **Migration** (C.4.2) | Enterprise Architects, Process Architects, Application Architects, Infrastructure Architects, Domain Architects, employees, shareholders | History of models | Designing, deciding, informing | Implementation and Migration | Plateau, Gap |
| **Implementation and Migration** (C.4.3) | (Operational) Managers, Enterprise and ICT Architects, employees, shareholders | Architecture vision and policies, motivation | Deciding, informing | Multiple layers / Multiple aspects | Goal, Requirement, Constraint, Work package, Implementation event, Deliverable, Plateau, Gap, Business actor, Business role, Location, Core element |

**Totals:** 13 (C.1: Composition 6 + Support 3 + Cooperation 2 + Realization 2) + 4 (C.2) + 5 (C.3) + 3 (C.4) = **25 detailed viewpoints** (C.2 intro distinguishes six; four have detailed sections).

## Selection Guidance (stakeholder concern → viewpoint)
- Organizational structure / competencies / authority / responsibilities → **Organization** (C.1.1).
- Application structure / data structure / information model → **Application Structure** (C.1.2), **Information Structure** (C.1.3).
- Infrastructure / platform / technology → **Technology** (C.1.4); physical environment → **Physical** (C.1.6).
- End-to-end overview / layering / change-impact → **Layered** (C.1.5).
- Product contents / value to customers → **Product** (C.1.7).
- How applications support business / are used → **Application Usage** (C.1.8); how technology supports applications → **Technology Usage** (C.1.9).
- Business-process interdependencies → **Business Process Cooperation** (C.1.10); application-landscape / service orchestration → **Application Cooperation** (C.1.11).
- How services are realized / how applications map to technology → **Service Realization** (C.1.12), **Implementation and Deployment** (C.1.13).
- Stakeholders/drivers/assessments/goals → **Stakeholder** (C.2.1); goal refinement to requirements → **Goal Realization** (C.2.2); requirements realized by core elements → **Requirements Realization** (C.2.3); full motivation overview → **Motivation** (C.2.4).
- Strategic overview → **Strategy** (C.3.1); capability map → **Capability Map** (C.3.2); value stream → **Value Stream** (C.3.3); outcomes produced → **Outcome Realization** (C.3.4); resource map → **Resource Map** (C.3.5).
- Architecture-change management → **Project** (C.4.1); transition/plateau-gap → **Migration** (C.4.2); programs/projects to architecture → **Implementation and Migration** (C.4.3).

Combine viewpoints for complementary concerns on ONE underlying model — never duplicate canonical elements for another view (see `SKILL.md` Canonical Model Integrity).

## Source Traceability
- Chapter 13 (viewpoint mechanism, 13.1–13.5) and Appendix C (Tables 22–47; C.1.1–C.1.13, C.2.1–C.2.4, C.3.1–C.3.5, C.4.1–C.4.3) — ArchiMate 3.2 (C226).
- Chapter 14 (viewpoints & viewpoints) for the goal/use of viewpoints; Chapter 15 (customization) for specialization of viewpoints.
- Viewpoint *selection* guidance is architectural interpretation (not normative); the per-viewpoint Stakeholders/Concerns/Purpose/Scope/Elements above are normative (Appendix C tables).
