---
name: ubiquitous-language
description: "Domain vocabulary, definitions, naming, and deterministic validation."
license: MIT
compatibility: Verified on Linux.
metadata:
  version: "0.1.0"
  author: "Architect profile (sjefsharp/skills)"
  tags: "ubiquitous-language, terminology, glossary, naming, ddd, validation, cue, vale"
  related-skills: "domain-driven-design, architecture-elicitation, archimate"
---

# Ubiquitous Language

## When to Use

Use when domain terminology is discovered, clarified, defined, approved,
renamed, deprecated, or applied; when ambiguous or conflicting terms arise;
when names for files, modules, types, functions, parameters, tests, docs, or
architecture elements are evaluated; and when a project needs one authoritative
vocabulary with deterministic checks.

Use for architecture interviews, models, documentation, requirements,
specifications, contracts, tests, and code names. Ordinary spelling correction,
file copying, or formatting without terminology interpretation does not need
this skill.

Do not use this skill to design bounded contexts or choose DDD patterns; use
`domain-driven-design` for that. This skill owns the operational vocabulary
and naming validation. It may use a bounded context as a scope, but it does
not teach context mapping or strategic DDD.

## Responsibility boundary

- This skill owns terminology discovery, preferred and deprecated terms,
  context-specific definitions, aliases, ambiguity, naming conventions,
  vocabulary evolution, and deterministic terminology/naming validation.
- `domain-driven-design` owns domain modeling, bounded contexts, context maps,
  and strategic/tactical design. It consumes approved terminology; it does not
  duplicate the vocabulary lifecycle or validators.
- `architecture-elicitation` owns stakeholder/domain knowledge elicitation and
  the capture of ambiguous or conflicting terms for resolution.
- `archimate` owns ArchiMate semantics and element typing. This skill supplies
  approved terminology for typed elements; it does not redefine ArchiMate
  concepts.
- `archi` preserves identifiers and native model integrity.

Avoid duplicated instructions, competing definitions, and circular skill
dependencies. The project vocabulary is authoritative for project terms; the
skill is methodology, not a project glossary.

## Operational loop

1. **Discover.** Collect terms from domain experts, artifacts, interviews,
   code, tests, documentation, and observed work. Record the source, context,
   and whether the term is established, proposed, ambiguous, or deprecated.
2. **Clarify.** For each central, reusable, or work-shaping concept, determine
   the meaning, scope, boundaries, exclusions, and examples. Distinguish a
   genuine term from ordinary language or a one-off detail.
3. **Resolve ambiguity.** Compare competing definitions and contexts. Prefer
   the domain expert or Architecture Authority for business meaning. Do not
   invent an approved definition. If a term legitimately differs by context,
   record separate scoped entries rather than forcing one meaning.
4. **Define.** Write a precise, non-circular definition with the preferred
   term, scope/context, aliases, deprecated status, examples, source/provenance,
   and approval status. Use the entry template and vocabulary schema.
5. **Validate.** Run deterministic checks: required fields, unique concept
   IDs, valid contexts, referential integrity, alias/deprecation links,
   approval/provenance, and naming rules. Then use review for semantic
   correctness and actual approval.
6. **Apply.** Use preferred terms consistently in architecture, requirements,
   code, tests, and documentation. Respect context scope and technical
   conventions. Do not require every technical identifier to appear in the
   business glossary.
7. **Evolve.** Treat term changes as first-class changes: impact analysis,
   deprecation/supersession, migration, verification, and communication.
   Preserve historical meaning where records still refer to it.

## Terminology model

A terminology entry describes one concept within one applicable bounded context
(or across contexts). The canonical record is machine-readable YAML per project;
Markdown entries are a derived human-readable view.

Required fields:

- `id`: stable concept identifier (for example `arch.principle`), unique.
- `term`: preferred term, meaningful and specific.
- `definition`: precise, non-circular, scoped meaning.
- `context`: bounded context name or `Cross-context`.

Optional fields:

- `aliases`: accepted alternative names/abbreviations.
- `deprecated_by`: concept or term that replaces it.
- `ambiguous`: boolean; true when the term legitimately has more than one meaning.
- `ambiguous_note`: why the term is ambiguous and what qualification is needed; required when `ambiguous` is true.
- `examples`: correct usage examples.
- `source`: authoritative origin (document, decision, expert, standard).
- `provenance`: who/where the entry came from and when.
- `approved_by`: approver and approval reference/date.
- `status`: `approved`, `provisional`, or `deprecated`.
- `related`: related concept IDs.
- `context_map`: explicit cross-context mappings when the same term differs.

Rules:

- One authoritative definition per concept per context.
- A context-specific definition takes precedence within its scope and does not
  automatically become a shared definition.
- `Cross-context` is only for meanings intended to span contexts.
- Approved definitions require explicit approval and provenance. Provisional
  entries are labeled and must not be presented as authoritative.
- Deprecated terms are retained for history and mapped to their replacement;
  they are not silently deleted.
- Identical terms in different contexts may have different definitions; that is
  valid when scoped and mapped.

See `references/terminology-model.md` for the full model and constraints.

## Naming

Meaningful names reduce ambiguity and maintenance cost. Evaluate identifiers
against domain meaning, language/framework conventions, and justified
exceptions.

- Prefer names that state the domain concept or behavior:
  `assessStakeholderConcern`, `registerArchitecturePrinciple`,
  `validateArchitectureHandoff`, `identifyBusinessCapability`.
- Reject meaningless production identifiers where deterministically detectable:
  `task1`, `task2`, `function1`, `processSomething`, `data123`, `doStuff`.
- Respect programming-language and framework conventions, established technical
  terminology, mathematical notation, generated code, and justified exceptions.
- Do not require every technical identifier to appear in the business glossary.
- Do not automatically rename existing code without considering semantics,
  compatibility, references, and tests. Propose a change set with evidence.
- Deterministic checks can catch generic tokens, reserved/procedural verbs in
  domain contexts, and convention violations where configured. They cannot
  prove that a name is semantically best. See
  `references/naming-rules.md` and `references/validation-boundaries.md`.

## Vocabulary mechanism (project-specific)

The reusable skill provides the method; each project owns its authoritative
vocabulary.

- Canonical source: one machine-readable file per project (for example
  `vocabulary.yaml`), containing version, contexts, and concept entries.
- Schema: a CUE schema validates structure, types, enums, and basic constraints.
  A Python validator adds uniqueness, cross-references, scope rules, and
  approval/provenance checks.
- Derivation: a generator produces the human-readable glossary and Vale
  terminology configuration from the canonical source. Generated artifacts are
  derived, not authoritative; edit the canonical source and regenerate.
- Validation: run CUE and the validator directly, through the hook, and in CI
  where practical. Use the same validator for direct CLI and CI.
- Do not maintain independent duplicate glossaries. If a glossary exists, make
  it generated or explicitly derived, with one authoritative source.
- Do not impose a universal language across bounded contexts. Recognize
  legitimate context-specific meanings and record mappings.

See `references/tooling.md` for commands, file layout, and the CUE/Vale
integration. The skill includes schema, templates, validators, and fixtures.

## Validation boundaries

Classify every check honestly:

1. **Deterministically enforceable:** required fields, types, enums, unique
   IDs, valid context references, referential integrity, deprecated/alias links,
   and configured naming patterns.
2. **Detectable terminology inconsistencies:** unapproved synonyms, ambiguous
   unqualified use, case/variant issues, and deprecated terms in documentation.
   These may be flagged with confidence and location; they are not semantic
   proofs.
3. **Context-dependent semantic judgments:** whether a definition is accurate,
   complete, appropriate, or truly scoped; whether a name is meaningful; whether
   a boundary is correct.
4. **Human approval requirements:** authoritative definitions, changes to
   approved terminology, and business-meaning decisions.

Do not claim deterministic proof of arbitrary semantic correctness. A passing
validator means the structure and configured rules are satisfied; it does not
mean the terminology is correct or approved. See
`references/validation-boundaries.md`.

## Enforcement and hooks

Use the lightest reliable native mechanism for approved policies. A hook can
validate changed artifacts at a lifecycle point and return actionable
diagnostics. Hooks cannot reliably block every operation, cannot prove semantic
correctness, and may be advisory. Document hook limitations and enforce
corresponding policies through direct CLI/CI validation where a hook cannot
reliably block. Ensure failures are distinguishable from validation failures,
prevent recursive loops, and avoid noise for legitimate identifiers. Do not
describe advisory behavior as deterministic enforcement.

## Integration with artifacts

- **Architecture interviews/models:** capture terms and ambiguities; apply
  approved terminology to typed elements; preserve ArchiMate semantics.
- **Documentation/requirements/specifications/contracts:** use preferred terms;
  flag deprecated/ambiguous terms; keep definitions in the authoritative
  vocabulary, not in duplicate prose.
- **Tests:** names and assertions should express domain concepts; do not force
  technical test helpers into the business glossary.
- **Files/modules/types/functions/parameters:** apply naming rules with
  language conventions and exceptions; do not rename automatically without a
  reviewed change set.

## Evaluation guidance

Evaluate the skill and its use by whether it:

- discovers and clarifies terminology with domain experts rather than inventing
  definitions;
- distinguishes context-specific meanings and avoids a universal vocabulary;
- produces valid, approved, traceable entries;
- applies deterministic checks without false positives/negatives on legitimate
  terms and identifiers;
- keeps terminology and DDD responsibilities separated without circularity;
- reports limitations and approvals honestly.

Do not treat model-based self-assessment as independent verification. Use the
fixtures and test suite for deterministic results, and record semantic
evaluations separately.

## References

- `references/terminology-model.md` — entry model, scope, and semantic constraints.
- `references/terminology-lifecycle.md` — discovery, approval, evolution, deprecation, migration.
- `references/validation-boundaries.md` — deterministic, detectable, semantic, and human gates.
- `references/naming-rules.md` — naming conventions, denylist, allowlist, and exceptions.
- `references/tooling.md` — CUE, Python validation, derivation, Vale, and commands.
- `assets/terminology-template.md` — Markdown entry template.
- `assets/vocabulary-template.yaml` — canonical project vocabulary template.