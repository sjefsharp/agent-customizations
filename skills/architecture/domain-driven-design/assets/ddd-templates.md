# DDD Templates and Checklists

Use these as starting points. Adapt them to the project and record provenance.
Do not treat a filled template as an approved domain model or vocabulary.

## Context map entry

```text
Context (source): <name>
Context (target): <name or external system>
Pattern: shared-kernel | customer-supplier | conformist | anticorruption-layer
         | published-language | separate-ways | partner | other: <name>
Direction: upstream -> downstream (state explicitly)
What is shared/translated/published: <meaning and mechanism>
Contract or language boundary: <reference or description>
Owner: <role/team>
Communication: <API/event/batch/manual> with consistency expectation
Constraints and risks: <...>
Change implications: <...>
Status: proposed | approved | deprecated
Provenance: <source/decision/date>
```

## Event storming agenda

```text
Scope and decision:
Participants and roles:
Domain experts:
Duration and format:

1. Frame the business area and the question.
2. Domain events (what happened, in domain language):
   - <event> — <source/author> — <confidence/notes>
3. Commands and policies:
   - <command> — trigger: <...> — policy: <...>
4. Actors and external systems:
5. Hot spots, conflicts, and exceptions:
6. Candidate context boundaries:
7. Open questions and owners:
8. Decisions and next steps:

Output: candidate model, context map entries, terminology gaps, open questions.
```

## Model review checklist

```text
Problem fit:
- Business capability/decision supported:
- Simpler alternative considered:

Language:
- Key terms and contexts:
- Ambiguities/synonyms/deprecated terms:
- Authority and approval status:

Boundaries:
- Bounded context(s) and rationale:
- Out of scope:
- Context map entries and mechanisms:
- Integration/translation and owner:

Model:
- Core concepts and identity/value distinctions:
- Invariants and aggregate boundaries:
- Domain/application service boundaries:
- Events/commands and consistency expectations:
- Persistence/implementation constraints:

Tactical patterns:
- Pattern and problem solved:
- Cost and alternative:
- Removal test:

Evolution and verification:
- Change impact:
- Approval and provenance:
- Deterministic checks and evidence:
- Semantic review and residual risk:
```

## Anti-pattern quick check

- Pattern without an identified invariant/use case.
- Context around a team, repository, deployment, phase, or agent role.
- Shared kernel or shared model without coordinated-change ownership.
- ACL without a translation need or test.
- Event used to bypass a required invariant.
- Universal vocabulary imposed across contexts.
- Definition presented as approved without source/approval.