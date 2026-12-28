# Terminology Lifecycle and Evolution

This reference describes how terminology is discovered, approved, applied,
deprecated, and migrated. It complements `terminology-model.md` and the
`ubiquitous-language` skill.

## 1. Discovery

Collect candidate terms from multiple sources and record evidence:

- domain expert interviews, workshops, and observed work;
- business rules, policies, processes, and decision logs;
- existing documentation, requirements, contracts, and models;
- code, tests, file/module names, and error messages;
- data fields, reports, queries, and external terminology;
- customer/stakeholder language and complaints.

For each candidate, record:

- term and variant/alias;
- proposed definition and scope/context;
- source and provenance;
- confidence and whether it is established or proposed;
- ambiguity, conflicts, and deprecation signals;
- whether it is central, reusable, or a one-off detail.

Do not treat every word as a domain term. Skip ordinary language and one-off
details unless they are central, reusable, or work-shaping. Do not invent a
definition to fill a gap; state what is unknown and ask the smallest
clarification.

## 2. Clarification and ambiguity resolution

Clarify meaning through examples, exceptions, decisions, and consequences:

- What does the term include/exclude?
- What is it not?
- When is it used, and by whom/which context?
- What is the relationship to nearby terms?
- What happens if the term is applied incorrectly?

Distinguish:

- **Synonym/alias:** another accepted name for the same concept in scope.
- **Homonym:** same form, different meanings; scope or disambiguate.
- **Conflicting definitions:** competing authoritative meanings; escalate to
  the domain expert/Architecture Authority.
- **Ambiguous term:** one form with multiple plausible meanings; require
  qualification or a scoped definition.
- **Deprecated term:** replaced; retain history and map to the replacement.

Do not silently choose a meaning. Record the decision, approver, and date. If
the term legitimately differs by context, create scoped entries and an explicit
cross-context mapping rather than broadening one definition.

## 3. Approval and authoritative status

Approval is explicit and attributable:

- **Provisional:** proposed, evidence-based but not approved. Label it; do not
  present it as authoritative.
- **Approved:** approved by the required authority (domain expert, Architecture
  Authority, or project owner) with provenance and a reference/date.
- **Deprecated:** replaced; retain the entry, mark it deprecated, and provide
  `deprecated_by` and migration guidance.

The skill must not persist an approved/changed definition without explicit
approval. It also must not present a provisional candidate as authoritative.
When a change is material, update the vocabulary and every affected artifact in
one coherent change set; do not leave duplicate authoritative sources.

## 4. Application

Use approved terms consistently in:

- architecture interviews, models, and documentation;
- requirements, specifications, and contracts;
- code, tests, file/module names, types, functions, parameters;
- communication and training.

Apply context scope. A context-specific definition takes precedence within its
scope. Do not transfer a meaning to another context without an explicit mapping.
Do not require every technical identifier to appear in the business glossary.
Respect technical conventions, generated code, mathematical notation, and
justified exceptions.

When a term is ambiguous or deprecated in a document, flag it for review or
replacement according to the policy. Prefer deriving terminology rules from the
canonical vocabulary; do not maintain a separate glossary as the source of truth.

## 5. Evolution and deprecation

A term change can affect meaning, obligations, integrations, and behavior.
Manage it as a change:

1. **Detect:** expert input, data, incident, review, or model change.
2. **Assess:** affected concepts, contexts, artifacts, identifiers, code, tests,
   integrations, and users.
3. **Decide:** clarify, rename, split, merge, deprecate, or redefine. Preserve
   historical meaning where records still refer to it.
4. **Approve:** required authority; record provenance.
5. **Implement:** update the canonical vocabulary, derived glossary/rules, and
   affected artifacts in a coherent change set. Use deprecation/supersession
   rather than silent redefinition.
6. **Verify:** deterministic checks, tests, and targeted review; record evidence
   and residuals.
7. **Communicate:** notify owners/users; update guidance where behavior or
   meaning changes.

Deprecation is not deletion. Keep the deprecated entry, mark it, link the
replacement, and provide a migration path. Remove history only when explicitly
authorized and safe.

## 6. Governance and single source of truth

- One authoritative vocabulary per scope (repository/bounded context/shared).
- Derived artifacts (glossary, Vale rules, JSON exports) are generated; edit the
  canonical source and regenerate.
- Do not maintain independent duplicate glossaries with competing definitions.
- Record provenance, approval, change history, and review status.
- Validate structure and references deterministically; use review for semantic
  correctness and approval.
- Keep project-specific vocabulary out of generic skills and out of public
  repositories when it is private. The skill carries method, not project data.