# Generic Metamodel & Metamodel Coverage

> Source: ArchiMate 3.1 Specification, Chapter 4 (Generic Metamodel) and Chapters 8-13 (layer-specific metamodel fragments). Figures 5, 12, 18 provide generic layer structure templates.

## Metamodel Structure

The ArchiMate metamodel organizes elements into:
- **Aspects:** Motivation, Strategy, Implementation & Migration (cross-cutting), plus the Core layers.
- **Layers:** Business, Application, Technology, Physical (Core Framework + Physical extension).
- **Abstraction:** Elements within a layer share the same abstraction level; subtypes inherit relationships only with subtypes within their own layer (per layer-specific metamodel fragments, not the generic templates Figures 5/12/18).

## Core Metamodel Rules (Ch. 4)

1. Every element can have composition, aggregation, and specialization relationships with elements of the **same type**.
2. Active structure elements are assigned to behaviour elements (assignment relationship).
3. Behaviour elements access passive structure elements (access relationship).
4. Behaviour elements serve other behaviour elements (serving relationship).
5. Structure elements realize other structure elements (realization relationship).
6. Elements can be specialized (Ch. 15) and profiled with attributes (Ch. 15.1).
7. Grouping and Location elements may aggregate/compose any concept (B.6).

## Element Inventory Coverage (100% of element types)

All element types from Chapters 6-11 and 13 are covered in `references/elements.md`:
- Motivation: 10 elements (Stakeholder, Driver, Assessment, Goal, Outcome, Principle, Requirement, Constraint, Meaning, Value)
- Strategy: 4 elements (Resource, Capability, Value stream, Course of action)
- Business: 14 elements (Actor, Role, Collaboration, Process, Function, Interaction, Service, Event, Object, Interface, Contract, Representation, Product + Location)
- Application: 9 elements (Component, Collaboration, Function, Process, Interaction, Service, Interface, Data object, Artifact)
- Technology: 14 elements (Node, Device, System software, Collaboration, Communication network, Distribution network, Path, Technology service/process/function/interaction/event, Artifact, Interface)
- Physical: 6 elements (Equipment, Facility, Material, Distribution network, Path, Node/Device physical)
- Implementation & Migration: 5 elements (Work package, Deliverable, Implementation event, Plateau, Gap)
- Cross-cutting: Grouping, Junction/Or-junction

## Relationship Type Inventory (100% of relationship types)

- **Structural (5):** Assignment, Aggregation, Composition, Realization, Specialization
- **Dependency (4):** Serving, Access, Influence, Association
- **Dynamic (2):** Flow, Triggering
- **Other:** Grouping/Location relationships (B.6), Relationship connectors

## Metamodel Coverage Status

| Coverage area | Status | Source |
|---|---|---|
| Generic metamodel (Ch. 4) | Covered | spec.txt Ch. 4 |
| Layer metamodel fragments (Ch. 8-11, 13) | Covered | spec.txt |
| Relationship types (Ch. 5) | Covered | spec.txt Ch. 5 |
| Normative relationship tables (App. B.5) | Covered | OCR'd + Archi XML cross-check |
| Derivation rules (App. B.2-B.3) | Covered | spec.txt B.2, B.3 |
| Restrictions (App. B.4) | Covered | spec.txt B.4 |
| Notation (App. A) | Covered | spec.txt A |
| Customization/specialization (Ch. 15) | Covered | spec.txt Ch. 15 |
