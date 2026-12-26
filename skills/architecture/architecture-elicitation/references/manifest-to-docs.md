# Manifest → Canonical Documents (Motivation Elicitation)

Topic: producing the canonical per-element and per-relationship Markdown documents required by the elicitation skill from a validated motivation manifest. The documents are intermediate specifications; the native `.archimate` model remains authoritative.

## When to use

- The skill prescribes one document per element and per relationship, and a manifest exists (or is about to be validated).
- You need deterministic naming, frontmatter, and related-ID links instead of hand-writing many files.

## Preconditions

1. Element IDs and relationship IDs are unique; element types are the ten motivation types; every relationship source/target resolves.
2. The manifest has been semantically validated with the skill's verifier (`validate_manifest`). This recipe is structure-only; it does not replace semantic validation.
3. Each element/relationship has exactly one canonical `document` path. Fill a missing path only after the document exists.

## Procedure

1. Slug each name: lowercase, replace non-alphanumerics with `-`, collapse repeats, trim leading/trailing `-`.
2. Canonical paths:
   - element: `docs/elements/<element-id>-<element-name-slug>.md`
   - relationship: `docs/relationships/<relationship-id>-<source-name-slug>-<relationship-type-lowercase>-<target-name-slug>.md`
   Use the manifest's `document` value when present and consistent; otherwise use the canonical path.
3. Compute `related`:
   - element: every relationship whose source or target is that element (comma-separated IDs, or `none`).
   - relationship: its source and target IDs.
4. Write each element document with frontmatter:
   ```
   ---
   archimate_id: <id>
   type: <type>
   name: <name>
   status: <proposed|approved|...>
   owner: Architect (agent)
   approved: <true|false>
   derived_from: <traceability>
   related: <comma-separated relationship IDs or none>
   document: <path>
   ---
   ```
   Body: `# <name>`, metadata lines, `## Documentation`, `## Traceability`, optional `## Properties`, `## Relationships` (outgoing/incoming with rationale).
5. Write each relationship document with the same frontmatter, plus source/target and direction. Body: `# <id>: <source> — <type> → <target>`, `## Rationale`, `## Direction` (state `realiser → realised` for Realization).
6. Set each `document` property only after the file exists. If existing `document` values disagree with the canonical path, reconcile explicitly and record the decision rather than silently overwriting.
7. Re-run the manifest semantic validator after any correction. Documents are not authoritative; the native `.archimate` model is.

## Pitfalls

- Do not generate documents from an invalid manifest. A direction error caught at manifest stage costs one fix; caught after generation, every affected document must be regenerated.
- Do not use generic `Association` where a precise relationship applies.
- Do not omit traceability or `related`; traceability is a property, not only prose.
- Do not create duplicate documents for the same concept across views; views select from the canonical set.
- Keep generated output outside any installed skill directory when the task forbids modifying skills; redirect verifier results files to scratch.

## Minimal example

```
---
archimate_id: stk-01
type: Stakeholder
name: Busy end users who listen while walking
status: approved
owner: Architect (agent)
approved: true
derived_from: Interview Q3 (stakeholder and concerns); Q11 (audio device/listening context assumption)
related: rel-01, rel-02, rel-03, rel-04, rel-05, rel-06
document: docs/elements/stk-01-busy-end-users-who-listen-while-walking.md
---

# Busy end users who listen while walking

**Type:** Stakeholder  
**Status:** approved  
**Approved:** true

## Documentation

Busy people who consume news while walking. They need convenience and trust.

## Traceability

Interview Q3 (stakeholder and concerns); Q11 (audio device/listening context assumption).

## Relationships

- Association → drv-01 (Information overload): Busy end users are affected by information overload.
```
