---
name: domain-driven-design
description: "Strategic and tactical DDD: domains, contexts, models, evolution."
license: MIT
compatibility: Verified on Linux.
metadata:
  version: "0.1.0"
  author: "Architect profile (sjefsharp/skills)"
  tags: "ddd, domain-modeling, bounded-contexts, ubiquitous-language, architecture, strategic-design, tactical-design"
  related-skills: "ubiquitous-language, architecture-elicitation, archimate, archi"
---

# Domain-Driven Design

## When to Use

Use when a domain boundary, model, or domain vocabulary is being designed,
changed, or challenged: identifying a domain or subdomain, splitting or merging
bounded contexts, choosing a context mapping, selecting tactical patterns,
evaluating whether a model is understandable, or evolving domain knowledge.
Use for business and domain modeling in any role; do not use it as a generic
microservices or architecture style guide.

Do not use when the task is only ArchiMate modeling mechanics (use `archimate`),
native model operations (use `archi`), stakeholder interviews (use
`architecture-elicitation`), or terminology maintenance (use
`ubiquitous-language`). DDD may still inform those activities; the skill owns
the modeling method, not their mechanics.

## Responsibility boundary

- This skill owns domain knowledge discovery, strategic and tactical design,
  bounded contexts, context mapping, domain modeling patterns, semantic
  boundaries, and model evolution.
- `ubiquitous-language` owns the operational vocabulary: discovery, preferred
  and deprecated terms, context-specific definitions, aliases, ambiguity,
  naming validation, and the authoritative project vocabulary.
- `architecture-elicitation` owns stakeholder and domain knowledge elicitation
  and the approval of architectural principles; it feeds this skill.
- `archimate` owns ArchiMate semantics and element/relationship typing; this
  skill does not force a one-to-one mapping between DDD patterns and ArchiMate
  types.
- `archi` owns native model operations and identifier preservation.

Do not duplicate operational terminology instructions here. Link to
`ubiquitous-language` and let it own the vocabulary lifecycle.

## Core method

1. **Frame the problem.** State the business capability, the decision to be
   made, the affected users or processes, and what "better" means. DDD is a
   modeling discipline, not a delivery methodology.
2. **Discover domain knowledge.** Elicit from domain experts, existing
   artifacts, observed work, and data. Separate business language from
   technical language. Record assumptions and open questions; do not invent
   approved definitions.
3. **Identify the domain and subdomains.** Distinguish the core domain,
   supporting subdomains, and generic subdomains. Weigh strategic value,
   differentiation, complexity, and risk, not technical convenience.
4. **Find bounded contexts.** A bounded context is an explicit boundary for
   a model and its language. It is not automatically a service, team,
   repository, workflow phase, or agent role. Look for inconsistent
   terminology, incompatible business rules, and different lifecycle or
   transaction boundaries.
5. **Model the domain.** Choose the lightest tactical model that preserves
   invariants and communicates the domain. Prefer a clear domain model and
   explicit boundaries over a large collection of patterns.
6. **Map contexts.** Document context relationships explicitly: shared kernel,
   customer/supplier, conformist, anticorruption layer, published language,
   separate ways, or partner. State the direction, the contract or translation
   mechanism, and the ownership.
7. **Validate.** Check that terms are consistent, boundaries are defensible,
   invariants are expressible, and the model supports the required decisions.
   Use deterministic validation for structure and references; use human review
   for semantic correctness.
8. **Evolve.** Treat model and vocabulary changes as first-class changes with
   provenance, impact analysis, migration, and approval. Preserve historical
   meaning where it still matters.

## Strategic design

- **Domain:** the business area and its knowledge. **Subdomain:** a part of
  the domain with a distinct model or level of effort.
- **Core domain:** the domain that differentiates the business and warrants
  the strongest modeling and design investment. **Supporting subdomain:**
  enables the core but is not the differentiator. **Generic subdomain:**
  solved by off-the-shelf or general-purpose capability.
- Classification is contextual and revisable. Do not label a subdomain core
  only because it is complex or visible.
- Use event storming, domain storytelling, user story mapping, or workshop
  techniques to surface events, mandates, policies, processes, and language.
  Choose the technique for the question, not as a ritual.
- A bounded context needs a shared understanding of boundary, model, and
  language. Document the boundary, the entities and aggregates inside it, the
  external systems it integrates with, and the language it uses.
- Context mapping is a design and integration decision. Record the upstream
  and downstream contexts, the integration pattern, the contract or translation
  boundary, the owner, and the consequences for change.
- A shared kernel is a strong coupling; prefer it only when two contexts
  genuinely share a model and accept coordinated change. An anticorruption
  layer protects a model from a foreign model; it is not a generic adapter
  around every dependency.

## Tactical design, pragmatically

Apply tactical patterns only where they solve a identified problem:

- **Entity** has identity and a lifecycle; **value object** is defined by its
  attributes and is immutable or safely compared. Do not make every concept an
  entity.
- **Aggregate** is a consistency boundary for invariants; the aggregate root
  is the external entry point. Keep aggregates small enough to transact
  reliably and cohesive enough to protect invariants. Do not use aggregates as
  generic service layers or transaction boundaries across unrelated business
  rules.
- **Domain service** handles logic that does not naturally belong to one
  entity or value object. **Application service** handles use-case orchestration
  and technical transactions; keep domain logic out of it.
- **Domain event** records something meaningful that happened that consumers
  may react to. Do not use events as a substitute for a required command or a
  synchronous invariant.
- **Repository** provides collection-like access to aggregate instances.
  **Factory** creates complex objects. Do not add them merely to satisfy a
  pattern checklist; an in-memory model or a simple constructor may be better.
- **Distributed transactions** are a consequence of boundaries, not a goal.
  Prefer explicit business invariants and eventual consistency where the
  domain allows it; document the trade-off.

Model-driven design connects a precise model to implementation. It is useful
when the model is stable and the mapping is verifiable; it is not a requirement
for every domain. Code is a model too, but it is not automatically a faithful
or complete model.

## Recognizing unnecessary complexity

Stop and question the design when:

- the proposed pattern has no identified invariant, use case, or integration
  problem it solves;
- a bounded context is created to match a team, repository, deployment unit,
  workflow phase, or agent role without a different model or language;
- a shared kernel, event bus, or service mesh is introduced before the
  interaction and consistency needs are understood;
- the model requires constant translation between contexts with no clear
  owner or contract;
- tactical patterns proliferate without reducing complexity or improving
  comprehension;
- the team cannot explain the model in domain language to a domain expert.

DDD does not require microservices, event sourcing, CQRS, a domain-specific
language, or every tactical pattern. Those are possible consequences of
specific needs, not definitions of DDD.

## Collaboration with domain experts

- Ask for examples, exceptions, decisions, and consequences; prefer concrete
  cases over abstract labels.
- Make tacit rules explicit, and expose conflicts between sources.
- Distinguish what the expert knows, what the artifact says, and what is
  inferred. Label provisional understanding.
- Do not invent approved domain definitions. When a term is ambiguous or a
  boundary depends on business meaning, ask the domain expert or the
  Architecture Authority, and record the question and the decision.
- Use the ubiquitous-language skill to capture approved terminology; keep this
  skill focused on boundaries, models, and decisions.

## Evolution

- Model and vocabulary changes have causes, impact, and migration. Identify
  affected contexts, terms, identifiers, artifacts, tests, and integrations.
- Prefer reversible or incremental changes; preserve historical meaning where
  records still refer to it. Use deprecation and supersession rather than
  silent redefinition.
- Re-run deterministic validation for structure and references; use review for
  semantic impact. Record evidence and approval.
- A changed model may require changes in documentation, contracts, code,
  tests, and training. Scope the change set explicitly.

## Evaluation guidance

Evaluate a DDD decision with questions such as:

- What business capability or decision does this model support?
- Which terms and meanings are stable, and which are context-specific?
- What invariant or use case justifies each boundary and pattern?
- What is the simplest model that preserves the important rules?
- What would break if this boundary, pattern, or integration were removed?
- What evidence supports the classification as core, supporting, or generic?
- What is the cost of change, and who owns it?

Distinguish established DDD principles, author-specific interpretations,
project conventions, proposed enforcement, and experimentally verified
behavior. Do not claim deterministic proof of arbitrary semantic correctness.

## Relationship to ubiquitous-language

`ubiquitous-language` owns the authoritative vocabulary and the operational
rules for terminology, naming validation, and vocabulary evolution. This skill
consumes approved terminology when modeling and mapping contexts. It does not
duplicate the vocabulary schema, approval workflow, or validators.

## References

- `references/ddd-modeling.md` — domains, subdomains, bounded contexts, context maps.
- `references/ddd-tactical.md` — entities, value objects, aggregates, services, events, repositories, factories.
- `references/ddd-evolution.md` — event storming, model-driven design, evolution, anti-patterns, when not to use DDD.
- `references/ddd-evaluation.md` — evaluation heuristics, misconceptions, and evidence discipline.
- `assets/` — templates and checklists for context maps, event storming, and model review.