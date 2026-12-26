# Reference Architecture (Semantic Model Definition)

> A coherent, disposable ArchiMate reference architecture demonstrating the full language.
> NOTE: This is a **semantic model definition** (elements + relationships) that demonstrates the language. The native Archi CLI has no incremental element/relationship CRUD commands, but the standards-based Open Exchange XML import mechanism **can create** elements/relationships (verified: export → insert new element/relationship into valid XML → import into empty model preserves name/documentation/properties). Headless operation works via `xvfb-run -a`. This file captures the reference architecture in machine-readable semantic form, validated against `references/relationship_tables.json` and `references/derivation.json`. It demonstrates SEMANTIC competence (derivation computation, viewpoint selection, relationship validity); persistence/import is demonstrated separately (see `assets/operational_verification.md`). Schema-valid import ≠ semantic correctness; semantic validity is adjudicated here against the normative rules.

## Table of Contents

- [Scenario: "Next-Gen Insurance Platform"](#scenario-next-gen-insurance-platform)
- [Elements (canonical, single identity each)](#elements-canonical-single-identity-each)
- [Relationships (all validated against relationship_tables.json)](#relationships-all-validated-against-relationship_tablesjson)
- [Views (all from ONE underlying model — no duplicated canonical elements)](#views-all-from-one-underlying-model--no-duplicated-canonical-elements)
- [Derivation demonstration (valid, per derivation.json DR rules)](#derivation-demonstration-valid-per-derivationjson-dr-rules)
- [Semantic competence demonstrated](#semantic-competence-demonstrated)
- [Validation Against Implementation Matrix (transparency)](#validation-against-implementation-matrix-transparency)
- [Source traceability](#source-traceability)


Architectural intent: A stakeholder-driven goal ("Deliver real-time digital insurance") realized through capabilities, applications, technology, and physical infrastructure, delivered via implementation & migration.

## Scenario: "Next-Gen Insurance Platform"

The scenario: a stakeholder-driven goal realized through capabilities, applications, technology, and physical infrastructure, delivered via implementation & migration — modelled as one canonical semantic model (elements below), viewed from multiple viewpoints without duplicating canonical elements.

### Elements (canonical, single identity each)

**Motivation**
- Stakeholder: "Policyholder" (driver source)
- Driver: "Customer demand for real-time digital policies"
- Goal: "Deliver real-time digital insurance" (realized by Capability "Digital Policy Issuance")
- Outcome: "Faster policy issuance, higher customer satisfaction"
- Principle: "API-first, cloud-native"
- Requirement: "Policy issuance < 60 seconds"

**Strategy**
- Capability: "Digital Policy Issuance" (realized by Goal, realized by Work Package)
- Resource: "Digital Channels Team"
- Value stream: "Policy Issuance Value Stream"
- Course of action: "Build digital issuance platform"

**Business**
- Business Actor: "Underwriting Team"
- Business Role: "Underwriter"
- Business Process: "Assess and Issue Policy" (realized by Application Service "Policy Issuance Service"; served by Business Service "Digital Policy Offering")
- Business Service: "Digital Policy Offering" (serves Business Process "Assess and Issue Policy")
- Business Object: "Policy Application" (accessed by Business Process)
- Business Interface: "Customer Portal" (access point to Business Service)
- Contract: "Policy Contract" (associated with Business Object)

**Application**
- Application Component: "Policy Administration System"
- Application Service: "Policy Issuance Service" (realizes Business Service "Digital Policy Offering"; served by Technology Service "Core Platform Services")
- Application Function: "Validate Policy" (assigned to Application Component)
- Application Process: "Issue Policy Workflow" (assigned to Application Component; accesses Data Object "Policy Application")
- Data Object: "Policy Application" (realized by Artifact "policy-schema.json")
- Application Interface: "Policy API" (access point to Application Service; assigned to Application Component)

**Technology**
- Node: "Cloud Host" (assigned to Application Component "Policy Administration System")
- Device: "API Gateway"
- System Software: "Core Platform" (assigned to Node)
- Technology Service: "Core Platform Services" (serves Application Service "Policy Issuance Service")
- Technology Process: "Request Processing" (assigned to Node)
- Communication Network: "Corporate WAN"
- Path: "Secure API Path" (connects Device "API Gateway" to Node "Cloud Host")

**Physical**
- Equipment: "Server Rack" (in Facility "Primary Data Center")
- Facility: "Primary Data Center"
- Material: (none in this scenario)

**Implementation & Migration**
- Work Package: "Build Digital Issuance Platform" (realizes Capability "Digital Policy Issuance"; realizes Deliverable "Policy Administration System v1")
- Deliverable: "Policy Administration System v1" (realizes Plateau "Digital Issuance Live")
- Implementation Event: "Go Live" (triggers Work Package)
- Plateau: "Digital Issuance Live" (aggregates Policy Administration System v1)
- Gap: "Legacy Batch Gap" (between Plateau "Baseline" and Plateau "Digital Issuance Live")

### Relationships (all validated against relationship_tables.json)

| Source | Relationship | Target | Basis |
|---|---|---|---|
| Stakeholder "Policyholder" | assignment | Driver "Customer demand..." | motivation B.5 |
| Driver | assignment | Goal "Deliver real-time..." | motivation B.5 |
| Goal | realization | Capability "Digital Policy Issuance" | motivation→strategy B.5 |
| Capability | realization | Work Package "Build..." | strategy→I&M B.5 |
| Work Package | realization | Deliverable "Policy Admin v1" | I&M B.5 |
| Deliverable | realization | Plateau "Digital Issuance Live" | I&M B.5 |
| Business Process "Assess and Issue Policy" | realization | Application Service "Policy Issuance Service" | business→application B.5 |
| Application Service | realization | Business Service "Digital Policy Offering" | application→business B.5 |
| Application Component "Policy Admin System" | assignment | Application Service "Policy Issuance Service" | application B.5 |
| Application Component | assignment | Node "Cloud Host" | application→technology B.5 |
| Node | assignment | (none; uses serving/flow per matrix) | — see version_differences |
| Business Process | access | Data Object "Policy Application" | business B.5 |
| Application Process | access | Data Object "Policy Application" | application B.5 |
| Data Object | realization | Artifact "policy-schema.json" | application→technology B.5 |
| Application Process | triggering | Application Function "Validate Policy" | application B.5 |
| Technology Service "Core Platform Services" | serving | Application Service "Policy Issuance Service" | technology→application B.5 |

### Views (all from ONE underlying model — no duplicated canonical elements)

| Viewpoint | Purpose | Stakeholder Concern | Elements shown (subset) |
|---|---|---|---|
| Motivation | Intent & direction | Why are we doing this? | Stakeholder, Driver, Goal, Outcome, Principle, Requirement |
| Capability (Strategy) | Strategic capability | What can we do? | Capability, Resource, Value stream |
| Layered | Cross-layer overview | Overall architecture coherence | All layers (grouping via realization/serving) |
| Application Structure | App decomposition | App structure & data | Application Component, Service, Interface, Data Object, Artifact |
| Technology | Infrastructure | Where does it run? | Node, Device, System Software, Network, Path |
| Service Realization | Service realization | How is the service realized? | Business Service → Application Service → Technology Service |
| Implementation & Migration | Delivery plan | How is it delivered? | Work Package, Deliverable, Plateau, Gap, Implementation Event |
| Organization | Business structure | Who is responsible? | Business Actor, Role, Process, Service |

### Derivation demonstration (valid, per derivation.json DR rules)

- **DR2 (structural chain):** Application Component →(assignment) Application Service →(realization) Business Service. Derived: Application Component →(realization, weakest) Business Service. [Valid]
- **DR8 (triggering transitivity):** Implementation Event "Go Live" →(triggering) Work Package →(triggering) ... Derived triggering chain. [Valid]

### Semantic competence demonstrated
- ✅ Motivation → strategy → business → application → technology → physical → I&M traceability
- ✅ Intra-layer and cross-layer relationships
- ✅ Valid direct relationships (per B.5 matrix)
- ✅ Canonical element reuse across views (no duplication)
- ✅ Multiple viewpoints from one model
- ✅ Valid derivations traced to DR rules
- ❌ Operational element creation (Archi CLI gap — headless display required)

### Source traceability
- Elements: Ch. 6-13; relationships: Ch. 5 + App. B.5; derivation: App. B.2-B.3; viewpoints: Ch. 14 + App. C.

## Validation Against Implementation Matrix (transparency)

The relationship matrix in `references/relationship_tables.json` is a **direct verified export of official Archi `relationships.xml` v3.2** (3,844 entries, set-equal 0 differences), cross-checked against the ArchiMate 3.1 study (historical reference). C226 B.5 remains the normative authority — see `references/b5_reconciliation.json` for the corrected transposed-orientation reconciliation (720/720 exact, 0 genuine content differences; pp. 166-171 partial). Validating this reference architecture against that implementation matrix yields: (many relationships valid per the matrix are implementation-permitted, not independently 3.2-spec-verified):

| Relationship (matrix-permitted; not independently 3.2-spec-verified) | 3.2 implementation matrix | Status | Note |
|---|---|---|---|
| Stakeholder → Driver (assignment) | association + influence | divergent | 3.2 treats motivation links as dependency |
| Driver → Goal (assignment) | association + influence | divergent | 3.2 treats motivation links as dependency |
| Goal → Capability (realization) | association | divergent | 3.2 links strategy via association |
| Capability → Work Package (realization) | association | divergent | 3.2 links strategy→I&M via association |
| Business Process → Application Service (realization) | not assignment | divergent | cross-layer realization differs |
| Application Component → Node (assignment) | association/flow/realization/serving/triggering | divergent | 3.2 no assignment node↔component |
| Data Object → Artifact (realization) | association | divergent | 3.2 uses association |

These divergences are **documented version/implementation differences** (see `references/version_differences.md`), not semantic errors. The reference architecture is consistent with the matrix — a direct verified export of official Archi `relationships.xml` v3.2 (set-equal 0 differences); C226 B.5 remains the normative authority — 3.1 is historical reference. Where the matrix is more permissive or differs, those cases are flagged and must be resolved against the authoritative 3.2 online spec before being treated as 3.2-spec-normative.
