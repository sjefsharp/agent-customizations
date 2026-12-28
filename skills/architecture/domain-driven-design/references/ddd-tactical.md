# DDD Tactical Design

This reference expands the tactical design core of `domain-driven-design`.
Apply patterns only where an invariant, use case, or integration need justifies
them. Prefer the simplest model that preserves the important business rules.

## 1. Entities and value objects

### Entity

- Has identity that persists through changes in attributes.
- Equality is normally identity-based, not attribute-based.
- Lifecycle and state transitions matter.
- Use an entity when the same thing must be tracked over time and distinguished
  from other things with similar attributes.

Avoid: an entity for every record; identity where a value description is
sufficient; persistent identifiers that leak technical concerns into the domain
without a business reason.

### Value object

- Defined by its attributes; equality is based on the values.
- Prefer immutability and self-validation; a value object should not be
  mutable in a way that creates ambiguous identity.
- Use for concepts with meaning and rules: amounts, ranges, dates, addresses,
  identifiers with a defined format, and quantities.
- Avoid value objects for everything; they can add ceremony without value.

### Design questions

- What is the identity of this concept, and does it outlive its attributes?
- What rules must always hold for a valid value?
- Does the concept need to be compared, searched, or persisted by value?
- Is a primitive type sufficient, or does a value object make the rule
  explicit and testable?

## 2. Aggregates and invariants

An aggregate is a consistency boundary for a cluster of domain objects that
must change together to preserve invariants. The aggregate root is the
external entry point; other members are accessed through it.

Guidance:

- Define the invariant first: what must always be true, and who may change the
  participating objects?
- Keep the aggregate small enough that a transaction or consistency boundary
  is understandable and performant. Large aggregates increase locking, merge
  conflicts, and complexity.
- Expose intent-revealing behavior on the aggregate root; do not let callers
  mutate internal state directly.
- Treat aggregate boundaries as a consistency decision, not an object-model
  preference. If two changes must be consistent, they likely belong in the
  same aggregate or require an explicit business process.
- Do not use an aggregate as a general transaction manager or a service layer.
- Document aggregate boundaries, invariants, and the allowed operations.
  Deterministic validation can check structure and references; it cannot prove
  that the invariant is correctly modeled.

Events or domain events may communicate that something happened after an
aggregate change. They do not replace the need to protect the invariant within
the aggregate.

## 3. Domain services and application services

### Domain service

- Holds domain logic that does not naturally belong to one entity or value
  object, such as a rule spanning several concepts.
- Keep it focused on domain behavior; avoid routing and persistence concerns.
- Use sparingly; a well-placed entity or value object behavior is often better.

### Application service

- Orchestrates a use case: load/cooperate, coordinate domain objects, handle
  technical transactions, and return a result.
- Should not contain core domain rules that belong in the model.
- May coordinate repositories, domain services, and events.
- Keep it testable and explicit about transaction and side-effect boundaries.

Do not confuse an application service with a domain service or a generic
controller. A controller is an entry point; an application service may be
invoked by it.

## 4. Domain events

A domain event records that something meaningful happened in the domain.
Use it when other parts of the system need to react or when an explicit
record of the occurrence is valuable.

Guidance:

- Name events from the past tense and the domain's perspective
  (for example, `StakeholderConcernRegistered`), not from a technical action.
- Include the information consumers need, without leaking unnecessary
  internal state.
- Distinguish events (things that happened) from commands (requests to do
  something) and from notifications (delivery messages).
- Eventual consistency means consumers may react later; document the
  consistency expectation and the failure handling.
- Do not use events as a hidden synchronous call or as a substitute for a
  required invariant. If the invariant must hold immediately, protect it in
  the model/transaction.
- Version events and define compatibility expectations; consumers may outlive
  the producer.

## 5. Repositories and factories

### Repository

- Provides collection-like access to aggregate instances, typically by
  identity or a domain query.
- Belongs on the application/boundary side of the domain model; it abstracts
  persistence.
- Do not let repositories embed business rules or become general-purpose
  domain services.
- One repository per aggregate is a common convention, not a law. Avoid
  repositories that expose internal aggregate structure unnecessarily.

### Factory

- Creates complex objects or aggregates, encapsulating construction rules and
  required invariants.
- Use when construction is non-trivial, has multiple valid forms, or needs to
  guarantee a valid state.
- Do not add a factory for every object; a constructor may be sufficient.
- Keep factory logic domain-meaningful, not a generic object mapper.

## 6. Persistence and boundaries

- The domain model should not depend on a particular database, framework, or
  storage format unless the domain itself requires it.
- Persistence concerns belong on the edge (repositories, mappers, adapters).
- If the domain model is inseparable from storage, ask whether the boundary is
  a modeling problem or a persistence problem.
- In-memory prototypes and tests can clarify the model before introducing
  infrastructure. Keep the test focused on behavior and invariants.

## 7. Tactical pattern checklist

Before adding a pattern, ask:

1. What problem does it solve that the simpler alternative does not?
2. What invariant or use case does it protect?
3. Who owns the concept and its behavior?
4. What is the cost in complexity, testing, and change?
5. Can the model communicate the same thing with fewer concepts?

If the answers do not justify the pattern, prefer the simpler model and record
the rationale.