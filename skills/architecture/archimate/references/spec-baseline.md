# Specification Baseline, Provenance & Coverage

Records *why* the rules in this skill are the ones they are, what has actually been
verified, and what has not. Read it before quoting a coverage claim or a provenance
claim; the tier distinctions are the point.

## Table of Contents

- [Normative baseline (target language version)](#normative-baseline-target-language-version)
- [Derivation and restriction status](#derivation-and-restriction-status)
- [Coverage tiers — do not collapse them](#coverage-tiers-do-not-collapse-them)
- [Provenance of `relationship_tables.json`](#provenance-of-relationship_tablesjson)
- [Cross-skill audit (2026-12-25)](#cross-skill-audit-2026-12-25)
- [Genuine remaining gaps](#genuine-remaining-gaps)
- [Acceptance representation rules](#acceptance-representation-rules)

## Normative baseline (target language version)

- **ArchiMate 3.2** — The Open Group Standard, Document **C226**, November 2019,
  updated February 2023 to correct a B.4 note; 207 pp.
- **ArchiMate 3.1** — Document **C197**, November 2019, 206 pp.
  **Historical reference only.** Never combined with 3.2 rules.
- Upstream evidence that Archi 5.x supports 3.2: the Archi 5 release blog
  (2023-03-06) states "Archi 5 has support for ArchiMate version 3.2"; the Archi
  version history confirms the 5.x lineage. Archi 5.8.0 was used for the pinned
  matrix export. See the `archi` skill for the operational toolchain.

## Derivation and restriction status

- **B.2–B.4 verified** against C226: DR1–DR8 and PDR1–PDR11 are identical to 3.1;
  **PDR12 (grouping potential derivation) is new in 3.2 (B.3.5)**; the B.4 explicit
  list is 16 items, recorded in `derivation.json`.
- The production engine is behaviourally tested for DR2/PDR12 and for B.4
  restrictions R1–R6 via real two-step chains plus an opposing DR4/R15 chain.
- `../scripts/verify_suite.py` passes 72/72 (35 catalog/engine cases + 17 derivation
  cases + 20 viewpoint evaluations). That is a representative subset.

## Coverage tiers — do not collapse them

| Tier | Claim actually supported | What it is not |
|---|---|---|
| Documentation coverage | 3.1 chapters/appendices reviewed historically; 3.2 element/relationship/derivation/viewpoint content documented in the `references` folder | The 3.2 B.2–B.4/App. C text is not fully studied; Known Gap in `version_differences.md` |
| Test-verified coverage | 72/72 representative cases pass, twice clean | Not exhaustive; a passing subset |
| Matrix coverage | `relationship_tables.json` holds 3,844 entries — a direct verified export of official Archi `relationships.xml` v3.2, set-equal 0 differences | The official implementation matrix, **not** independent normative verification of the 3.2 spec |
| Independent normative verification | 720 normative pairs from C226 pp. 168 + 172 reconcile 720/720 with 0 genuine content differences under the transposed orientation; 12 casing-normalization pairs | pp. 166–171 are text-only with no detectable grid and remain partial |

Two corollaries worth stating in any report: a passing suite does not prove complete
specification coverage, and the implementation matrix is not independent normative
verification. "Complete", "lossless", "independent" and "100% verified" must each
name the evidence that would establish them.

## Provenance of `relationship_tables.json`

- Source: official Archi `relationships.xml` v3.2 artifact,
  pinned at tag `release_5.8.0`, commit `ee6508693dc3` (immutable, not `master`).
- Contents: exactly 3,844 `<source>/<target relations="…">` entries; set-equal to the
  checked-in file (0 differences). `relationships-keys.xml` confirms the 11-letter
  encoding (a=Access … v=Serving); `archimate.ecore` carries element/relationship
  type definitions; `viewpoints.xml` carries the 25 official viewpoints (declares
  version 3.0, still a valid baseline in Archi 5.8).
- Regenerate and verify: `python3 scripts/generate_relationship_matrix.py` — exits 0
  iff reproducible and set-equal with the checked-in matrix. Record `sources` with
  pinned URL, pinned tag, full commit SHA, per-artifact sha256 checksums, and the
  canonical `allowed_relationships` checksum.
- **Pinning rule:** use tags/commits, never `master`. Master can receive post-release
  normalization commits (line endings, etc.) that change bytes without changing
  semantics, so content may be set-equal while provenance stops being reproducible.

## Cross-skill audit (2026-12-25)

- The `architecture-elicitation` skill is installed
  (its own verifier + results). jArchi 1.12 is installed in the Archi drop-ins directory (built
  from pinned source, MIT) and registers the `script.runScript` provider; it closes
  native-CLI CRUD/navigation/view gaps but is **not** a semantic validator and does
  not compute derivations.
- The model round-trip is **count- and type-distribution-preserving**, not proven
  content-level lossless. Do not upgrade it to "lossless" without a content diff.
- **Capability rule:** base cross-skill capability claims on current installed skill
  contracts and verification evidence — not on historical session context or memory.
- **Discovery rule:** verify a skill exists by recursively searching the whole skills
  root for the skill entry file. A flat `skills/<name>/` assumption is unreliable and has
  produced false "not installed" conclusions.

## Genuine remaining gaps

1. Independent per-cell verification of the 3.2 B.5 matrix for pp. 166–171
   (text-only, `find_tables` returns empty even though matrix text is present).
2. A jArchi fixture relationship (`BusinessObject` → `BusinessProcess` Realization)
   is flagged prohibited-by-matrix. Recorded as a documented observation pending
   matrix/fixture semantic review; do not silently change the fixture or the matrix.
3. jArchi 1.12 quirks: the 3-argument `createElement(type, name, folder)` does not
   relocate into a folder (lands at root); `children("connection")` type-filter and
   connection `.relationship` accessor return 0/none — verify connections via the
   `children()` total or Open Exchange XML `sourceConnection`.
4. `../scripts/validate_model.py` computes ordered **two-step** derivations only; it
   does not compute transitive closure over derived relationships (3+ steps). Recompute
   those from `derivation.json` when they matter.

## Acceptance representation rules

- A view's native viewpoint must be explicitly assigned. Unassigned is a
  representation gap, not a semantic violation, and must not be reported as one.
- Export, OCR, pixel analysis or structural validation do not establish human
  readability. If visual inspection is unavailable, mark visual acceptance UNVERIFIED
  and request human review; never substitute a passing export/OCR/pixel result.
- Custom properties (`manifestId`, `status`, `traceability`, `rationale`) are
  metadata, not built-in attributes. The native model is authoritative; track sync
  risk and verify by re-parsing and matching `manifestId`, not internal IDs.
- A passing suite is not acceptance of the integration. Report the verification domain
  and result separately; never upgrade a structural PASS into semantic, visual, or
  human acceptance.