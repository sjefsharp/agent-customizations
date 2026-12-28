# DDD Evolution, Facilitation, and Limits

This reference expands the evolution and practical-limits sections of
`domain-driven-design`. It is methodology, not a project-specific vocabulary.

## 1. Event storming and collaborative discovery

Event storming is a workshop technique for exploring a domain through events,
policies, commands, actors, and time. It is one way to surface knowledge, not
a mandatory process or a complete model.

A practical agenda:

1. **Frame the scope.** State the business area, the decision the workshop
   must support, and the participants. Include domain experts and people who
   do the work; avoid inviting only technical stakeholders.
2. **Capture domain events.** Ask what has happened, in chronological or
   process order. Use the domain's language. Distinguish events from commands
   and decisions.
3. **Add policies and commands.** What must happen in response? Who or what
   triggers it? Which rules apply?
4. **Mark hot spots and boundaries.** Look for areas of complexity, conflict,
   or many rules. Use them to discuss context boundaries, not to draw them
   mechanically.
5. **Validate with examples and exceptions.** Ask for concrete cases,
   edge cases, and what happens when something fails or is delayed.
6. **Record open questions.** Do not force consensus. Capture assumptions,
   disagreements, and the owner for resolution.
7. **Translate to design.** Map the resulting events, policies, and entities
   to candidate models and context boundaries. Keep the workshop output
   traceable to the model decisions.

Facilitation principles:

- Use meaningful domain terms; consult `ubiquitous-language` before introducing
  or redefining them.
- Separate business language from technical language.
- Make tacit rules explicit; challenge absolutes politely.
- Record provenance: who said what, when, and with what confidence.
- Do not invent domain definitions or approvals. Provisional statements are
  labeled and resolved with the domain expert or Architecture Authority.

Event storming is not required for every domain. A short elicitation, a
workshop, or a structured review may be sufficient. Choose the method for the
question and the participants.

## 2. Model-driven design

Model-driven design connects a precise model to implementation. It can improve
consistency and communication when the model is stable and the mapping is
verifiable.

Options range from informal domain models and code as the model, to
domain-specific languages, model-transformation tools, and generated code.
Consider:

- **Code as model:** the implementation expresses the model; tests and
  reviews protect the important behavior. Simple, direct, and often sufficient.
- **Precise external model:** a formal or executable model used to generate or
  check code. Valuable when the domain has complex, verifiable rules or when
  multiple implementations must stay aligned.
- **Domain-specific language:** a notation for a bounded part of the domain.
  Useful when the language captures domain concepts and rules; risky when it
  becomes a general-purpose or unmaintained language.

Costs: modeling overhead, tool/format maintenance, mapping drift, and the risk
of generating code that does not express the real domain. Validate the
mapping with tests and domain-expert review. Do not assume a model artifact is
authoritative over working code and observed behavior; use explicit provenance
and decide which source is authoritative for which purpose.

## 3. Evolution of models and vocabulary

Models and language evolve. Treat change as a managed process:

1. **Detect.** Identify a changed concept, rule, boundary, or term from
   expert input, data, incidents, or design review.
2. **Assess impact.** Find affected contexts, models, terms, identifiers,
   artifacts, integrations, tests, and users. Use deterministic checks for
   structure and references; use review for semantics.
3. **Decide.** Choose the change: clarify, rename, split, merge, deprecate, or
   redefine. Preserve historical meaning where records still refer to it.
4. **Approve.** Obtain the required approval from the domain expert or
   Architecture Authority before persisting an authoritative change. Label
   provisional work as provisional.
5. **Implement and migrate.** Update the authoritative vocabulary, models,
   documentation, contracts, code, and tests as a coherent change set. Use
   deprecation and supersession rather than silent redefinition.
6. **Verify.** Re-run validators, tests, and targeted review. Record evidence,
   residuals, and any accepted limitations.
7. **Communicate.** Notify affected owners and users; update training or
   guidance where the change affects behavior or meaning.

Evolution is not only refactoring. A terminology change can change meaning,
obligations, or integration behavior. Scope and validate accordingly.

## 4. Anti-patterns and warning signs

- **Pattern collection:** adding entities, value objects, aggregates, services,
  repositories, and events without identified problems.
- **Distributed domain:** splitting a coherent invariant across services or
  aggregates without an explicit business process.
- **Anemic domain:** all behavior in services or code, with data objects that
  carry no rules.
- **God model:** one model or context that tries to serve every use case.
- **Shared everything:** a shared kernel or shared model that couples many
  contexts and blocks independent change.
- **Event misuse:** events as a replacement for required consistency, or as
  an unversioned integration mechanism.
- **Context by org chart:** boundaries that follow teams or repositories
  rather than model and language.
- **Vocabulary inflation:** a universal glossary that forces one meaning across
  contexts and hides legitimate differences.
- **Invented authority:** definitions presented as approved without a source or
  approval.

Warning signs: the model cannot be explained in domain language; invariants
are implicit or contradictory; change requires touching many contexts; terms
are redefined silently; patterns outnumber clear requirements.

## 5. When DDD is not the primary tool

DDD is most valuable when a domain has complex business rules, rich language,
and decisions that depend on domain understanding. It may be unnecessary or
overkill when:

- the work is a simple CRUD or configuration change with stable rules;
- the domain is generic and a purchased or standard solution fits;
- the problem is primarily non-functional (performance, security, availability)
  rather than domain modeling;
- the team lacks domain expertise or time for collaborative modeling;
- a lightweight data or process model is sufficient and a large DDD model
  would add cost without improving decisions.

Use the lightest tool that preserves the important business rules and
communication. DDD principles can still inform naming, boundaries, and
evolution without a full model.