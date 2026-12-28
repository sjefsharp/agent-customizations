# Terminology Model

This reference defines the machine-readable vocabulary record and its semantic
constraints. It replaces the legacy entry model. The project owns the data; this
document owns the method and schema intent.

## 1. Scope

A terminology entry describes one domain concept within one applicable bounded
context, or across contexts. Repository-specific terms remain in the repository
that owns them. A shared definition does not silently override
repository-specific terminology in that repository.

The canonical source is a single machine-readable file (YAML by convention).
Human-readable glossary output and terminology validation configuration are
derived from it. The skill is not a project glossary.

## 2. Required fields

| Field | Meaning | Constraints |
|---|---|---|
| `id` | Stable concept identifier | Non-empty; unique across the vocabulary; stable across renames; preferably dot-separated lowercase segments |
| `term` | Preferred term | Non-empty; meaningful; not a placeholder; scoped to the entry |
| `definition` | Precise meaning in scope | Non-empty; non-circular; no unresolved placeholders |
| `context` | Bounded context name or `Cross-context` | Must match a declared context or the allowed shared scope |

Optional fields:

| Field | Meaning | Constraints |
|---|---|---|
| `aliases` | Accepted alternative names/abbreviations | List of non-empty strings; aliases are accepted variants, not competing preferred terms |
| `deprecated_by` | Replacement concept ID or term | Must resolve to an existing concept/term; deprecated entries should declare a replacement |
| `ambiguous` | Boolean; true when the term legitimately has more than one meaning | `true` when ambiguous; otherwise absent or `false` |
| `ambiguous_note` | Why the term is ambiguous and what qualification is needed | Required when `ambiguous` is `true`; otherwise optional |
| `examples` | Correct usage examples | List of non-empty strings; examples should be realistic |
| `source` | Authoritative origin | Document, decision, expert, standard, or observation with reference |
| `provenance` | Who/where the entry came from and when | Non-empty for approved/provisional entries; include author/source and date where available |
| `approved_by` | Approver and approval reference/date | Required for `approved`; may name a role or authority and a reference |
| `status` | Lifecycle state | `approved`, `provisional`, or `deprecated` |
| `related` | Related concept IDs | Must resolve; duplicates avoided |
| `context_map` | Explicit cross-context mappings | Mapping to scoped concept IDs or terms; used when the same term differs by context |

Additional constraints:

- `status: deprecated` should have `deprecated_by`; the replacement should be
  resolvable. Deprecated entries remain for history and are not silently
  deleted.
- `status: approved` should have `approved_by` and `provenance`. Provisional
  entries are explicitly labeled and must not be presented as authoritative.
- `ambiguous: true` should include an `ambiguous_note` explanation and, where
  possible, guidance on qualification or a preferred scoped term.
- Aliases should not duplicate the preferred term case-insensitively within the
  same context unless explicitly justified; duplicates are detected and reported.
- A term may appear with different definitions in different contexts. This is
  valid when each entry is scoped and the relationship is clear. Do not merge
  them into one cross-context definition.

## 3. Markdown entry format (derived/readable)

The canonical source is YAML. Markdown is a derived human-readable view. A
Markdown entry, when maintained directly (for legacy compatibility), uses:

```markdown
## <Term>

**ID:** <stable-id>
**Definition:** <Definition>
**Context:** <Context>

**Aliases:** <aliases>
**Status:** <status>
**Source:** <source>
**Approved by:** <approver/date>
**Examples:** <examples>
```

Required Markdown attributes are `Definition` and `Context`; `ID` is required
for machine-readable use. Attribute order is canonical. Structural validation
can check fields, references, placeholders, and same-context duplicates. It
cannot establish semantic correctness, equivalence, suitability, or actual
user approval.

## 4. Semantic constraints

- Each canonical term has one authoritative definition per context.
- Definitions are precise, non-circular, and unambiguous as far as domain
  knowledge allows.
- A term may have different definitions in different bounded contexts.
- A context-specific definition takes precedence within its context and does
  not automatically become a shared definition.
- `Cross-context` applies only to definitions intended to span contexts.
- New or changed approved definitions require explicit user/domain-expert or
  Architecture Authority approval before they are persisted as authoritative.
- Provisional entries must be visibly labeled.
- Deprecated terminology is retained with a replacement and migration guidance.

Structural validation can check fields, references, placeholders, uniqueness,
and scope. Semantic correctness, equivalence, suitability, and actual approval
require contextual reasoning or human evidence; the validator does not claim to
verify them.

## 5. Validation versus semantics

Deterministic validation answers: is the record well-formed, unique, scoped,
referenced, and configured correctly? It does not answer: is the definition
true, complete, or the best description? That requires domain expertise and
approval. Keep these categories separate in reports and diagnostics.