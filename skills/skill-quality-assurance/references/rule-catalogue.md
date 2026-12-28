# Rule catalogue — skill-quality-assurance policy `qa-1.0.0`

One owning implementation: `tools/skill-qa/check.py`. One policy: `tools/skill-qa/policy.yaml`.
Every rule has a stable ID, an authority, a scope, a severity, an algorithm or rubric,
examples, boundary tests, and (where relevant) an approved exception.

Severity: **BLOCKER** = objective portable conformance or approved promotion condition;
**MAJOR** = Hermes-native requirement or material quality defect requiring disposition;
**MINOR** = guidance/hygiene; **ADVISORY** = observation. For the first pilot the
500-line, 5,000-token and 100-line TOC rules are **advisory** (reported as MINOR/warn).

Counting conventions (local policy, recorded for reproducibility):

- **Physical lines**: `splitlines()` count; a trailing newline does not add a line;
  1-indexed for TOC placement.
- **TOC**: must start within the first 100 physical lines; completeness is measured
  against H2 headings (the TOC heading itself is excluded); anchors are compared after
  collapsing hyphen runs, and literal anchors are recorded.
- **Tokens**: estimate only — whitespace tokens × 1.35, rounded (`whitespace-estimate v1`).
  This is not a tokenizer measurement and must be labeled an estimate.
- **Manifest**: sorted `relative path → SHA-256`, excluding `.git`, `__pycache__`,
  `.pytest_cache`, and `.pyc`/`.pyo`; digest over the sorted entries.

## Rule table

| ID | Rule | Authority | Severity | Algorithm / rubric | Boundary tests | Exception |
|---|---|---|---|---|---|---|
| SQ-R01 | Valid YAML frontmatter, single document, unique keys | Agent Skills specification (portable) + Hermes loader | BLOCKER | Parse with a duplicate-key-aware safe loader; reject non-mapping or missing fence | duplicate key, missing fence, non-mapping, BOM | none |
| SQ-R02 | Portable `name`: lowercase kebab, 1–64, equals parent directory | Agent Skills specification | BLOCKER | Regex + basename equality | uppercase/space/dot name, mismatch, >64 | none |
| SQ-R03 | Required metadata (`name`, `description` portable; `license`, `platforms`, `version`, `author` Hermes authoring) | Specification (required fields) + Hermes native authoring (extensions) | BLOCKER for name/description; MAJOR for missing Hermes authoring fields | Presence and non-empty checks; type checks where declared | missing description, empty license, non-string platforms | documented portability exception |
| SQ-R04 | Hermes extensions isolated under `metadata.hermes`; unknown keys flagged | Hermes native convention | BLOCKER for unknown `metadata.hermes` keys; MAJOR if `metadata` absent without `.hermes` when extensions are used | Allowlist `tags`, `related_skills`, `requires`, `default_prompt`; partition top-level vs extension | unknown extension key, `metadata` not a mapping, `metadata.hermes` not a mapping | none |
| SQ-R05a | Portable description ≤ 1,024 characters | Agent Skills specification | BLOCKER | Character count of the string value | 1,024 vs 1,025; multi-byte characters counted as characters | none |
| SQ-R05b | Effective Hermes index budget (default 60) reported separately | Hermes native behavior at the installed revision | MAJOR (truncation changes what the model sees) | Compare length to `effective_limits.hermes_description_limit`; record the visible prefix | exactly 60, 61, empty | approved exception with observed truncation evidence |
| SQ-R06 | SKILL.md < 500 physical lines (guidance) | Local policy (advisory, pilot) | MINOR / warn | `splitlines()` count | 499/500/501 fixtures | owner may enforce later |
| SQ-R06b | Body < 5,000 tokens (guidance, estimate) | Local policy (advisory) | MINOR / warn | `whitespace-estimate v1`, labeled | estimator unit test; large body fixture | owner may enforce later |
| SQ-R07 | Markdown over 100 lines: complete navigable TOC in first 100 lines (guidance) | Local policy (advisory, pilot) | MINOR / fail | TOC heading within first 100; entries resolve (canonical anchors); all H2 present | 100/101 lines, missing entry, unresolved anchor, TOC too late | owner may enforce later |
| SQ-R08 | Checker self-test / boundary suite | Local policy (meta) | BLOCKER when `--self-test` and any fixture fails | Run fixtures; require expected status per case; a failure must fail the overall verdict | each fixture case | none |
| SQ-R09 | References: package-relative, resolvable, no escapes, no machine-specific link targets | Agent Skills portability + local policy | BLOCKER for escapes/absolute link targets; MAJOR for unresolved package references or absolute/home file-like paths; WARN for absolute/home examples | Resolve against file dir or skill root; flag `..` segments, absolute/home in links, missing package-prefixed paths; external artifact paths ignored | broken ref, escape, absolute link, external path, artifact filename | documented environment-scoped exception |
| SQ-R10 | Consistent headings and anchors | Local quality | MAJOR | Duplicate heading text; TOC anchor resolution | duplicate heading, anchor mismatch | none |
| SQ-R11 | Collision/shadowing across effective roots | Hermes resolution semantics (same-tier ambiguity refused) | BLOCKER for duplicate names across roots; else pass | Collect `name` from each root; duplicates reported with paths | two roots with same name; one root | approved precedence record |
| SQ-R12 | Script syntax with recorded interpreter versions | Local quality + reproducibility | MAJOR | `bash -n`, `py_compile`, `node --check`; record versions | syntax error, missing interpreter (error) | files not executed (documented) |
| SQ-R13 | Security: no embedded credentials; no undocumented pipe-into-shell | Local policy + upstream guidance | BLOCKER for secrets; MAJOR/warn for risky patterns | Declared pattern set (versioned), placeholder/variable exclusion, documented scope | fake key, placeholder, remote pipe into a shell, variable assignment | approved exception with justification |
| SQ-R14 | Dependency justification: bundled deps/lockfiles referenced | Local maintenance | MAJOR (warn if unreferenced) | Inventory jar/wheel/tgz/lock/requirements; check SKILL.md mention | unreferenced dependency, documented waiver | documented waiver |
| SQ-R15 | Edit-mode knowledge preservation: map requirements/procedures/examples/constraints/evidence | Requirements engineering + separation of concerns | BLOCKER when manifest missing sections; N/A in create mode | Require `--edit-manifest` with the five sections; verify coverage | create mode (N/A), invalid JSON, missing section | documented exception with coverage evidence |
| SQ-R16 | Promotion binding to exact revision + content manifest | Approved promotion condition | BLOCKER | `--expect-revision`; manifest SHA-256; report mismatch | mismatch, missing revision, clean pass | none for promotion |
| SQ-R17 | No silent skip / exit-code contract; completeness and provenance of required checks | Local policy (meta) | BLOCKER if a mandatory rule has no result; exit 2 on incomplete | Compare policy rule IDs to results; emit exit 0/1/2/3 per contract | missing rule, internal error, clean run | none |
| SQ-R18 | Activation: positive triggers and anti-triggers | Local quality + Hermes selection | MAJOR | Presence of "When to Use" and "Do not activate"/anti-trigger (bullets/bold allowed) | missing anti-trigger, bold/bulleted form | documented scope exception |
| SQ-R19 | Responsibility separation/granularity and overlap across skills | Local quality | MINOR / warn | Description Jaccard ≥ 0.6 across roots; overlap report | near-identical descriptions, distinct descriptions | documented separation |
| SQ-R20 | Context cost vs budget (estimate) | Local policy | MINOR / warn | Estimated tokens vs `context_budget_tokens` (default 8,000) | over/under budget | none |
| SQ-R12 | Script syntax with recorded interpreter versions; read-only (no bytecode writes) | Local quality + reproducibility | MAJOR | `bash -n`, `compile()` for Python (no `py_compile`), `node --check`; record versions | syntax error, missing interpreter (error), `__pycache__` not created | files not executed (documented) |
| SQ-R16 | Promotion binding to exact reviewed Git tree + content manifest; runtime artifacts excluded; symlinks compared as link targets | Approved promotion condition | BLOCKER | Compare checked manifest to `git ls-tree`/`cat-file` at the revision, excluding `__pycache__`/`.pytest_cache`/`*.pyc`/`*.pyo` and treating mode 120000 as a link target; tracked/untracked/deleted/renamed differences fail; missing/unreadable tree fails | clean, tracked change with same HEAD, untracked add, delete, rename, stale/inconsistent verdict | none for promotion |

## Notes on authority and scope

- Portable conformance comes from the Agent Skills specification; Hermes-specific fields
  and the effective 60-character budget come from the installed Hermes revision, not
  from the portable spec. They are reported separately (R05a vs R05b).
- Security checks are pattern-based within a declared scope (`security.pattern_set_version`).
  They are not a substitute for a dedicated secret scanner, code review, or runtime
  analysis.
- Guidance limits are advisory for the first pilot; changing them to BLOCKER requires a
  policy change and the same promotion path as any candidate.
- Estimates are labeled; a WARN never becomes a PASS, and a SKIP/N/A always carries a reason.