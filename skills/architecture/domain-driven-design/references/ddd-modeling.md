# DDD Modeling: Domains, Contexts, and Maps

This reference expands the strategic design core of `domain-driven-design`.
It is methodology, not a project-specific vocabulary. Use the
`ubiquitous-language` skill for authoritative terms and definitions.

## 1. Domain and subdomain analysis

### 1.1 Terms

- **Domain**: the subject matter of a business area, including the knowledge,
  business rules, and processes involved.
- **Subdomain**: a distinct part of the domain with its own model and level
  of effort. Subdomains are an analysis tool, not necessarily deployment or
  organizational units.
- **Core domain**: the domain that differentiates the business and deserves
  the strongest modeling and design investment.
- **Supporting subdomain**: supports the core but is not the primary
  differentiator.
- **Generic subdomain**: a problem that is common enough that a general-purpose
  or purchased solution is usually preferable.

### 1.2 Classification discipline

Classify by strategic value and differentiation, then test the classification:

1. What does the business do better or differently than alternatives?
2. Which capabilities are central to the value proposition?
3. Which capabilities are commodity or low-differentiation?
4. What is the cost and risk of building versus buying or reusing?
5. What evidence supports the classification (strategy, market position,
   process criticality, data, expertise)?

Complex, large, or visible subsystems are not automatically core. A core
domain can be small in scope but decisive. A generic subdomain can be
expensive to build and still generic. Record the rationale and the date;
revisit when strategy or the business changes.

Do not force a three-way classification. Some domains are mixed; some
subdomains are alliances or shared capabilities. The classification should
guide investment and design attention, not create labels for their own sake.

### 1.3 Discovery inputs

Use multiple sources and reconcile them:

- domain expert interviews and workshops;
- existing business processes, policies, and decision logs;
- reports, queries, and data that reveal how the business actually works;
- customer or stakeholder evidence;
- existing models and documentation, treated as evidence rather than truth;
- observed work and exceptions.

Separate:

- **business language** (what experts say and mean);
- **technical language** (frameworks, infrastructure, data structures);
- **project language** (roles, phases, tasks, tools).

Do not silently translate one into another. Record where a technical term maps
to a business concept, and where it does not.

## 2. Bounded contexts

### 2.1 Definition

A bounded context is an explicit boundary within which a specific domain model
and its language apply consistently. It is not defined by a technology,
repository, deployment, team, or workflow phase alone. Those may coincide with
a context for practical reasons, but the boundary must be justified by model
and language consistency.

Signs that a boundary is needed:

- the same term has different meanings or rules;
- business rules or invariants conflict;
- lifecycle, transaction, or rate-of-change expectations differ;
- different actors or external systems interact with different aspects;
- a model would become crowded or unclear if extended.

Signs that a boundary is not needed:

- one model and one language serve the whole scope;
- the proposed boundary only separates technical concerns;
- the split would create more translation and coordination than it removes;
- the same invariants and terms would have to be maintained twice.

### 2.2 What to record for a context

- Name (prefer a domain term, not a component name).
- Purpose and the business capability it serves.
- In scope and out of scope.
- The language and key terms (with authority in `ubiquitous-language`).
- Core model elements and invariants at a summary level.
- External systems, contexts, and integration patterns.
- Owner and decision rights.
- Change and lifecycle expectations.
- Known open questions and assumptions.

Do not enumerate every entity in a context map. Record the boundary and the
model commitments that matter for integration and evolution.

### 2.3 Contexts are not automatically:

- microservices or services;
- databases or schemas;
- repositories or modules;
- teams or team boundaries;
- workflow phases (for example, intake, review, approval);
- agent roles or assigned tasks;
- deployments or environments.

These may align with a context for operational reasons, but alignment is a
separate decision. A workflow phase can be a process within one context; an
agent role is a technical or organizational role, not a domain model boundary.

## 3. Context mapping

### 3.1 Purpose

A context map describes how contexts and their models relate, and how meaning
is preserved across boundaries. It is a communication and design artifact, not
a deployment diagram. Record the relationship, direction, mechanism, and owner.

### 3.2 Common patterns (non-exhaustive)

- **Shared kernel**: two or more contexts share a model or part of it. Use
  only when sharing is intentional, the model is stable enough, and
  coordinated change is acceptable. It creates coupling.
- **Customer/Supplier**: a downstream customer expects a particular upstream
  model or interface. The supplier may accommodate customer needs; the
  relationship should be explicit, including who prioritizes change.
- **Conformist**: the downstream context adopts the upstream model without
  translation. Acceptable when the upstream model is stable and suitable, or
  when the cost of adaptation outweighs the benefit. It couples the downstream
  to upstream semantics.
- **Anti-Corruption Layer (ACL)**: a translation boundary protects a model
  from a foreign model or external feed. It should translate meaning, not
  merely move data. Define the translation rules and their tests.
- **Published language**: a well-defined, shared language/interface is
  published for multiple contexts. It requires governance and versioning.
- **Separate ways**: contexts interact through explicit, well-defined
  interfaces or events, with independent models. This is often the cleanest
  when the contexts are genuinely independent.
- **Partner**: a relationship with another organization or team whose
  constraints and cooperation must be acknowledged; the map records the
  partnership and its impact.

These are patterns from the DDD literature, not mandatory choices. The right
pattern depends on the meaning, the rate of change, the ownership, and the
cost of coupling. A context may use different patterns for different
relationships.

### 3.3 What a map entry should state

- Source and target context (or external system).
- Relationship pattern and direction.
- What is shared, translated, or published.
- The contract or language boundary, and its owner.
- Synchronization/communication mechanism (for example, API, events, batch)
  and its consistency expectations.
- Known constraints, risks, and consequences for change.
- Status (proposed, approved, deprecated) and provenance.

Do not infer a relationship from a shared term, a shared repository, or a
network connection. A shared word is not a shared model.

### 3.4 Validation

Structural checks can verify that references exist, IDs are unique, and the
document follows its schema. They cannot prove that a relationship is the
right business design. Semantic review must confirm:

- the boundary matches the model and language;
- the pattern matches the actual coupling and ownership;
- the translation or contract is defined and testable;
- the consequences for change and consistency are understood.

### 3.5 Validator scope and limits

Run the context-map validator from the project directory. Its YAML input and
optional JSON report must stay within that directory.

The context-map validator (`scripts/validate-context-map.py`) checks a structural subset of the full map-entry standard: declared contexts, unique context names, relationship references, direction validity, statuses, duplicate relationships (same source+target+pattern), placeholder values (`tbd`, `none`, `n/a`, `-`, `unknown`, `todo`, `placeholder`), `pattern: other` requiring a `pattern_note`, shared-kernel coupling warnings, pattern/direction warnings, and orphan-context warnings. It does not check `contract`, `consistency`, `constraints/risks`, `change implications`, or `provenance`; those are reviewed semantically.

Known limits:
- The validator has no CUE schema; structural YAML parsing plus the checks above is the contract.
- It does not cross-check the vocabulary, so it cannot detect `Claim`/`Policy`/`Mode` ambiguity across contexts (a `ubiquitous-language` concern).
- Approval evidence/provenance for map entries is not verified by the tool.
- Deprecated relationships remain in counts with no replacement requirement.
- Warnings are non-blocking; there is no `--strict`.
- Duplicate relationships are keyed on source+target+pattern, so multiple distinct mechanisms on the same pair are flagged as duplicates; use distinct directions/mechanisms in the mechanism field and treat the finding as a review prompt.
- Arbitrary extra fields are ignored; case-sensitive context names; no cycle or reciprocal-interaction check.

## 4. Common modeling mistakes

- Creating contexts around technical layers or deployable units.
- Using a context map as a service catalog.
- Assuming one universal vocabulary across all contexts.
- Treating a shared term as proof of a shared model.
- Modeling every noun as an entity or every process as an aggregate.
- Adding an ACL for every external dependency without a translation need.
- Recording a pattern without the contract, owner, or change implications.
- Classifying subdomains without evidence or a review date.