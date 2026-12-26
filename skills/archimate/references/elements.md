# ArchiMate Element Semantics & Selection Guidance

> Source: ArchiMate 3.1 Specification, Chapters 4-13 (Generic Metamodel + layer elements). Select elements by architectural MEANING, not by notation shape. One architectural concept = one canonical model identity.

## Table of Contents

- [Generic Metamodel Principles (Ch. 4)](#generic-metamodel-principles-ch-4)
- [Element Catalogue by Layer / Aspect](#element-catalogue-by-layer--aspect)
- [Cross-Cutting Elements](#cross-cutting-elements)
- [Selection Heuristics](#selection-heuristics)
- [Common Semantic Errors](#common-semantic-errors)


- Elements have identity, name, documentation, properties.
- Elements relate via structural, dependency, dynamic, and other relationships.
- Composition/aggregation/specialization apply within the same element type (same-type).
- Active structure, passive structure, behaviour. Internal and external structure/behaviour.
- Abstraction levels; layers and aspects.

## Generic Metamodel Principles (Ch. 4)

Generic metamodel principles (Ch. 4): active/passive structure vs behaviour; internal/external structure; abstraction levels; composition/aggregation/specialization within the same element type; profiling (Ch. 15.1) and specialization (Ch. 15.2). One architectural concept = one canonical model identity. Elements are catalogued by layer/aspect below.

## Element Catalogue by Layer / Aspect

### Motivation
| Element | Meaning | When to use |
|---|---|---|
| Stakeholder | Individual/group with interest in the architecture | Identify who cares |
| Driver | External/internal condition motivating the architecture | Why the architecture is needed |
| Assessment | Evaluation of a driver/goal | Risk/impact analysis |
| Goal | Desired result to achieve | High-level intent |
| Outcome | End result for a stakeholder | Value achieved |
| Principle | Guiding directive | Governance/constraints on decisions |
| Requirement | Need the architecture must satisfy | Binding condition |
| Constraint | Limitation on the architecture | Boundary |
| Meaning | Knowledge referenced by the architecture | Semantic association |
| Value | Importance/utility to a stakeholder | Value delivered |

### Strategy
| Element | Meaning | When to use |
|---|---|---|
| Resource | Asset available to the organization | What you have |
| Capability | Ability to deliver value | What you can do |
| Value stream | Sequence of steps delivering value | How value flows end-to-end |
| Course of action | Plan to achieve a goal | How to get there |

### Business
| Element | Meaning | When to use |
|---|---|---|
| Business actor | Entity capable of behaviour | Who performs |
| Business role | Responsibility for behaviour | Who is accountable |
| Business collaboration | Aggregate of roles | Team/unit |
| Business process | Flow of events producing result | How work flows |
| Business function | Internal behaviour of a unit | What a unit does |
| Business interaction | Behaviour of a collaboration | How units cooperate |
| Business service | Exposed behaviour with interface | What is offered |
| Business event | State change | Triggers |
| Business object | Passive data/information | What is acted on |
| Business interface | Access point to a service | How it's accessed |
| Contract | Formal agreement | Commitment |
| Representation | Perceivable form of an object | How data appears |
| Product | Offering of services | What's packaged for customers |

### Application
| Element | Meaning | When to use |
|---|---|---|
| Application component | Encapsulated application structure | Building block |
| Application collaboration | Aggregate of components | App team |
| Application function | Internal application behaviour | App does |
| Application process | Flow of application events | App workflow |
| Application interaction | Behaviour of components together | Apps cooperate |
| Application service | Exposed application behaviour | App offers |
| Application interface | Access point to app service | App exposed via |
| Data object | Passive application data | App data |
| Artifact | Concrete file/executable | Physical app element |

### Technology
| Element | Meaning | When to use |
|---|---|---|
| Node | IT infrastructure element | Where it runs |
| Device | Physical computing device | Hardware |
| System software | OS, middleware, database | Platform |
| Technology collaboration | Aggregate of nodes | Infra team |
| Communication network | Network for transporting data | Connectivity |
| Distribution network | Network for distributing energy/materials | Physical distribution |
| Path | Link between nodes | Connection |
| Technology service | Offered IT behaviour | Infra offers |
| Technology process/function/interaction/event | Technology behaviour | Infra behaviour |
| Technology interface | Access point to tech service | Infra exposed via |
| Artifact | Concrete technology element | Deployment unit |

### Physical
| Element | Meaning | When to use |
|---|---|---|
| Equipment | Physical machine/tool/instrument | Physical actor |
| Facility | Physical resource/building | Location |
| Material | Physical matter processed | Goods |
| Distribution network | Physical distribution network | Physical connectivity |
| Path | Physical connection | Physical link |

### Implementation & Migration
| Element | Meaning | When to use |
|---|---|---|
| Work package | Series of actions with time/resource constraints | Planned work |
| Deliverable | Precisely-defined result of a work package | Output |
| Implementation event | Instantaneous state change | Milestone/trigger |
| Plateau | Stable state during a limited time | Baseline/target state |
| Gap | Difference between two plateaus | What must change |

## Cross-Cutting Elements
| Element | Meaning |
|---|---|
| Location | Place where elements are located (counts as core) |
| Grouping | Groups any concepts (not a relationship; see B.6) |
| Junction / Or-junction | Relationship connectors for dynamic behaviour |

## Selection Heuristics

- **Actor vs Role vs Collaboration:** actor performs; role is responsible; collaboration aggregates roles.
- **Process vs Function vs Service:** process = flow; function = internal behaviour; service = exposed behaviour.
- **Behavior vs Structure:** behavior is triggered/accessed; structure is assigned/composed/aggregated.
- **Passive structure:** data object/artifact/object/contract/representation/product/material — accessed by behavior, realized by structure/technology.
- **Motivation vs Strategy:** goal/outcome/principle/requirement = WHY/intent; capability/resource/value-stream/course-of-action = HOW/direction.
- **Mission/Vision:** NOT native ArchiMate elements — model as specialized Driver/Goal or document the specialization justification.
- **When to specialize:** only when no native equivalent exists; document parent concept + inherited relationships (Ch. 15).

## Common Semantic Errors

- Using assignment where realization is meant.
- Serving across non-adjacent layers without derivation justification.
- Modelling mission/vision as plain elements without specialization justification.
- Treating a permitted relationship as the appropriate one (syntactic valid ≠ semantic appropriate).
- Duplicating an element per view instead of reusing canonical identity.
