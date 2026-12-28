# DDD Evaluation, Misconceptions, and Evidence

This reference supports evaluation and critical use of `domain-driven-design`.
It distinguishes established principles, author-specific interpretations,
project conventions, proposed enforcement, and verified behavior.

## 1. Evaluation heuristics

Assess a DDD approach or artifact with concrete questions:

- **Problem fit:** what business capability, decision, or risk does the model
  address? Would a simpler model suffice?
- **Language:** can domain experts explain the model using their language?
  Are terms defined with context, and are legitimate differences preserved?
- **Boundaries:** do bounded contexts follow model and language consistency?
  Are integrations and translation mechanisms explicit and owned?
- **Invariants:** what rules must always hold, and where are they protected?
  Are aggregates consistent with those rules, or are they artificial?
- **Patterns:** does each tactical pattern solve an identified problem? What is
  the cost, and what would be removed if it were deleted?
- **Change:** what is the cost of change, and who owns it? Are evolution and
  migration paths explicit?
- **Evidence:** what supports the core/supporting/generic classification and
  the boundary decisions? Is the evidence current and traceable?
- **Verification:** which checks are deterministic (structure, references,
  naming), which are detectable inconsistencies, and which require human or
  domain-expert judgment?

A model can be structurally valid and semantically wrong. A linter can prove
that an identifier is generic or that a term is deprecated; it cannot prove
that the model is useful, that a boundary is correct, or that a definition
matches expert meaning.

## 2. Common misconceptions

### "DDD requires microservices"

No. DDD is a domain modeling and design discipline. Microservices are one
deployment/architecture style, and many DDD applications use a modular
monolith. Boundaries may inform deployment, but they are not identical.
Architecture style is a separate decision driven by operational, organizational,
and scalability concerns.

### "Every domain needs complex tactical patterns"

No. Start with the model and the invariants. Entities, value objects, and
explicit behavior may be enough. Aggregates, domain events, repositories, and
factories are responses to specific needs. A pattern without a problem is
complexity.

### "Ubiquitous Language is simply a glossary"

No. A glossary is one artifact. Ubiquitous Language is a shared,
evolving language and collaboration practice: discovery, clarification,
context-specific definitions, preferred usage, and consistency across
artifacts. A glossary without governance and use can become a stale list.

### "Every technical identifier must belong in the business glossary"

No. Business terminology belongs in the domain vocabulary; technical
identifiers (framework names, generated names, mathematical notation, internal
codes) may follow technical conventions and exceptions. Do not require every
function, variable, or file to appear in a business glossary. Do not rename
working code solely to match a glossary; consider semantics, compatibility,
and references.

### "A linter can prove semantic correctness"

No. Deterministically enforceable rules can check structure, naming
prohibitions, references, and known deprecated terms. Detectable inconsistencies
can be flagged. Context-dependent meaning, adequacy, and approval require human
or domain-expert judgment. A clean validation report is not proof that the model
or text is correct.

### "One universal vocabulary should cover all contexts"

No. The same term can legitimately mean different things in different bounded
contexts. Context-specific definitions take precedence within their scope.
Cross-context definitions should be explicit and reserved for meanings that
genuinely span contexts. Do not transfer a term's meaning to another context
without an explicit mapping.

### "DDD is the same as event-driven architecture or CQRS"

No. Those are related but distinct design options. DDD may inform when events,
CQRS, or other patterns are appropriate, but they are not requirements and can
be used without DDD.

### "A bounded context is a service, team, or workflow phase"

No. A bounded context is a model/language boundary. It may align with a
service, team, or phase for operational reasons, but alignment is a separate
decision. Do not classify workflow phases, agent roles, or assigned tasks as
DDD bounded contexts without a domain-model rationale.

## 3. Source and evidence discipline

Maintain a source register with:

- author and work;
- URL or publication identifier;
- access date;
- licensing and permitted use;
- what the source supports (principle, interpretation, example, mechanism);
- whether the material was directly consulted, previewed, or inferred.

Distinguish:

- **Established DDD principle:** widely articulated in the primary literature
  and practice.
- **Author-specific interpretation:** a particular author's emphasis or
  extension; useful, but not universal.
- **Project convention:** a local decision; document it as such.
- **Proposed enforcement:** a validation rule or hook; describe whether it is
  deterministic, advisory, or gated, and what it does not check.
- **Experimentally verified behavior:** observed with a named method, input,
  and result.

Do not claim to have consulted a purchased book or inaccessible material.
Do not present a model-based self-assessment as independent verification.
Record false positives, false negatives, execution overhead, and limitations.

## 4. Review checklist

- Is the problem fit and the intended benefit explicit?
- Are domain knowledge sources identified, with disagreements and open questions?
- Are subdomains classified with rationale and evidence?
- Are bounded contexts justified by model/language consistency, not org or tech?
- Is each context map entry explicit about pattern, direction, mechanism, and owner?
  The integrated suite also runs `scripts/validate-context-map.py` on valid and invalid fixtures and checks the expected error codes. Run the integrated suite from the Ubiquitous Language skill when both packages are available.
- Are invariants identified and protected without unnecessary aggregate size?
- Are tactical patterns justified, or is the simpler model preferable?
- Is terminology authoritative, context-specific, and free of invented definitions?
- Are changes scoped, approved, migrated, and verified?
- Are limitations, false positives/negatives, and residual risks documented?
