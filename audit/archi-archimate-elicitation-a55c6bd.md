# Skill Quality Assurance — audit of the architecture corpus at a55c6bd

- **Audited revision:** `a55c6bd4c4677fa1294fe691fd75770bc5f643bd` (`origin/main`, `main`)
- **Checker:** `tools/skill-qa/check.py` `checker_version 1.0.0`, `policy_version qa-1.0.0`
- **Scope:** `skills/architecture/archi`, `skills/architecture/archimate`, `skills/architecture/architecture-elicitation`
- **Edits applied:** **none**. This is an audit. Any change is a separate scoped change proposed to the owner.
- **Out of scope:** the two profile-local skills (`architecture-assessment`, `iterative-improvement`), the DDD worktree and PR #22.

## Method

1. Reverified `origin/main` = `a55c6bd4c4677fa1294fe691fd75770bc5f643bd`; the worktree was created from that revision.
2. Read each `SKILL.md` in full and enumerated every package file.
3. Ran the deterministic checker per skill with the exact revision (`--expect-revision` not used for audit; the manifest and commit are recorded).
4. Measured descriptions, physical lines, TOC/anchor consistency, reference resolution (file-relative or skill-root-relative), script syntax (`bash -n`, `py_compile`), and secret/pattern hits.
5. Ran the checker self-test (9 boundary fixtures) to prove the checker itself at 100/101 and 499/500/501 lines.

Self-test result: **9/9 pass** (100/101 TOC, 499/500/501 lines, duplicate key, name mismatch, broken reference, path escape).

## Results

| Skill | Files | Manifest SHA-256 (prefix) | Exit | Blockers | Majors | Minors | Notes |
|---|---|---|---|---|---|---|---|
| `archi` | 23 | `af7da2a3565b6e58c79a` | 3 | 0 | 1 | 1 | 18 pass, 2 not-applicable, 2 warnings (token estimates) |
| `archimate` | 22 | `cebedc80868a9d5c767c` | 3 | 0 | 1 | 1 | 18 pass, 2 not-applicable |
| `architecture-elicitation` | 10 | `c0d018ae21675141cb13` | 3 | 0 | 0 | 1 | 19 pass, 2 not-applicable |

Exit 3 means **no blockers, but MAJOR/MINOR findings require disposition at promotion**. No objective portable blocker was found in any of the three skills.

## Findings

### archi (415 physical lines, description 56 chars)

| Rule | Status | Evidence | Proposed improvement (separate change) | Verification |
|---|---|---|---|---|
| SQ-R18 | MAJOR fail | `when_to_use=True anti_trigger=False` — the skill has "When to Use" but no "Do not activate"/anti-trigger section | Add an explicit "Do not activate" boundary: pure ArchiMate semantics belong to `archimate`, stakeholder elicitation to `architecture-elicitation` | Re-run; expect SQ-R18 pass |
| SQ-R07 | MINOR fail | TOC starts line 17, 19 entries, anchors resolve; `missing_h2=['when-to-use']` — the H2 "When to Use" is absent from the TOC | Add the missing TOC entry (and any others the next run reports) | Re-run; expect SQ-R07 pass |
| SQ-R06b / SQ-R20 | MINOR warn | `estimated_tokens=9792` (whitespace-estimate v1, words×1.35) vs 5,000 guidance / 8,000 context budget | No change required for the pilot: guidance is advisory and the estimate is labeled. If the owner later enforces 5,000, move stable detail to references | Re-run with the declared estimator; treat as an estimate |

### archimate (147 physical lines, description 59 chars)

| Rule | Status | Evidence | Proposed improvement (separate change) | Verification |
|---|---|---|---|---|
| SQ-R09 | MAJOR fail | `checked=173`; unresolved: `scripts/cache/verify_final.json` (generated cache path) and `references/providers.md` (from `assets/refinement_report.md`; no such file in this package) | Correct the stale asset reference to the actual path, and either remove the generated-cache path or mark it as a non-reference output | Re-run; expect SQ-R09 pass |
| SQ-R07 | MINOR fail | 147 lines; no "Table of Contents" heading within the first 100 lines | Add a TOC before line 100 | Re-run; expect SQ-R07 pass |

### architecture-elicitation (232 physical lines, description 57 chars)

| Rule | Status | Evidence | Proposed improvement (separate change) | Verification |
|---|---|---|---|---|
| SQ-R07 | MINOR fail | TOC starts line 16, 13 entries, all anchors resolve; `missing_h2=['version-baseline-and-normative-authority']` | Add the missing TOC entry | Re-run; expect SQ-R07 pass |

No security, frontmatter, name, dependency, script-syntax or collision findings were recorded for any of the three skills. Script syntax checks passed for all `.sh` and `.py` files; no credentials or remote-pipe patterns were found (the one credential-shaped string in `verify-all.sh` is a self-test placeholder/variable and is excluded by the declared pattern scope).

## What this audit does not establish

- It is **not** ArchiMate semantic validation. The `archimate` skill remains authoritative for semantics; this checker only inspects the skill package.
- Token figures are **estimates** (whitespace-estimate v1), not tokenizer measurements.
- The 500-line, 5,000-token and 100-line TOC rules are **advisory** for the first pilot (D1); they are reported, not blocking.
- The checker does not execute skill scripts or model tools; it syntax-checks them.

## Proposed separate scoped changes (not applied)

1. `archi`: add an anti-trigger section and the missing TOC entry.
2. `archimate`: correct the stale asset reference, handle the cache path, and add a TOC.
3. `architecture-elicitation`: add the missing TOC entry.

Each would be a separate PR/commit, re-audited at its exact revision, with the checker verdict bound to that revision. None modifies the three skills' behavior or evidence.