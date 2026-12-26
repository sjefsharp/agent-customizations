# Relationship Semantics & Normative Tables

> Source: ArchiMate 3.1 Specification, Chapter 5 (Relationships) and Appendix B (Relationships, Normative). Machine-readable matrix: `references/relationship_tables.json`. Derivation rules: `references/derivation.json`.

## Relationship Type Definitions (Ch. 5)

### Structural Relationships
- **Assignment:** Active structure assigned to behaviour. Shows responsibility.
- **Aggregation:** Element composed of other elements at same level ("part of").
- **Composition:** Stronger aggregation — whole decomposes into parts; parts belong to one whole.
- **Realization:** One element realizes another (e.g., behavior realizes service; artifact realizes data object).
- **Specialization:** One concept is a specialization of another (Ch. 15).

### Dependency Relationships
- **Serving:** One behaviour/service serves another; or structure serves behaviour.
- **Access:** Behaviour accesses passive structure (read/write).
- **Influence:** One element influences another (e.g., goal influences principle).
- **Association:** General relationship between elements without specific semantics.

### Dynamic Relationships
- **Flow:** Passage of data/value between behaviour elements (access passed on).
- **Triggering:** One behaviour element triggers another (causal, temporal).

### Other
- **Grouping / Location:** Group any concepts (B.6); not true relationships in the derivation sense.
- **Junction / Or-junction:** Relationship connectors for dynamic behaviour (branching/merging).

## Directionality & Usage

All relationships are directed (source → target). Direction matters:
- Assignment: active structure → behaviour
- Access: behaviour → passive structure
- Serving: behaviour → behaviour (or structure → behaviour)
- Realization: realizing element → realized element
- Flow: source behaviour → target behaviour (data/value passed)
- Triggering: triggering behaviour → triggered behaviour

## Normative Relationship Tables (App. B.5)

The complete allowed-combination matrix is `references/relationship_tables.json` (3,844 directed entries, generated from the official Archi implementation `relationships.xml` v3.2 and cross-checked against the ArchiMate 3.1 normative B.5 tables via OCR).

Letter codes (spec B.5): a=access, c=composition, f=flow, g=aggregation, i=assignment, n=influence, o=association, r=realization, s=specialization, t=triggering, v=serving.

**Key principle:** A relationship being syntactically permitted does NOT make it semantically appropriate. Select relationships by intended meaning.

## Cross-Layer Relationships (Ch. 12)

- Business → Application/Technology: serving, realization.
- Application → Technology: serving, realization.
- Derived cross-layer relationships via B.2-B.3 chains (e.g., technology object → data object → business object gives indirect realization).
- Realization chains span layers; serving chains span layers.

## Source Traceability

- Ch. 5: Relationship definitions.
- App. B.5: Normative relationship tables (allowed combinations).
- Ch. 12: Relationships between core layers.
- B.6: Grouping, plateau, relationships between relationships.
