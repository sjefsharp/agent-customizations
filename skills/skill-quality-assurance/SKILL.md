---
name: skill-quality-assurance
description: "Audit and validate a skill package's SKILL.md structure and scripts: frontmatter/name, line/token limits, table of contents, package-relative references, script naming, documented commands, evaluation coverage when supplied, and deterministic exit codes. Use when drafting, reviewing, refining, or promoting a skill and you need a repeatable structural verdict."
license: MIT
compatibility: Requires Python 3.11+ with PyYAML and skills-ref.
metadata:
  version: "1.2.2"
---

# Skill Quality Assurance

`skill-quality-assurance` checks a skill package's SKILL.md, references, and scripts for structural quality: frontmatter/name/description, line/token limits, table-of-contents completeness/accuracy, package-relative references, script naming and command integrity, reference depth/link completeness, optional evaluation coverage, and deterministic exit codes. It is a standalone, repository-agnostic reviewer. It does not execute skill code, validate domain semantics or script behavior, publish, hook into a tool runtime, or bind Git revisions.

Every finding has a rule ID, severity, status, location, evidence, applicability, rationale/authority, proposed improvement, and verification. Structural findings are separate from semantic judgments; a WARN is never a PASS, and a SKIP/N/A always carries a reason.

## Table of Contents

- [1. When to Use](#1-when-to-use)
- [2. Do not activate](#2-do-not-activate)
- [3. Scope and portability](#3-scope-and-portability)
- [4. What it checks](#4-what-it-checks)
- [5. Workflow](#5-workflow)
- [6. Finding format](#6-finding-format)
- [7. Script naming](#7-script-naming)
- [8. Deterministic checker and exit codes](#8-deterministic-checker-and-exit-codes)
- [9. Gotchas](#9-gotchas)
- [10. Authoring checklist](#10-authoring-checklist)
- [11. Evaluation and iteration](#11-evaluation-and-iteration)
- [12. Non-goals and sources](#12-non-goals-and-sources)

## 1. When to Use

Use this skill when:

- A skill package is drafted, imported, refined, or reorganized and its SKILL.md needs a structural review.
- You need a deterministic check of line limits, TOC completeness/accuracy, and package-relative references.
- You are preparing a skill for review and need a repeatable, package-local verdict.

Do not use it to model a domain, operate a tool, elicit requirements, publish a skill, hook into a runtime, or enforce a repository workflow. Those belong to their own owners.

## 2. Do not activate

Do not activate this skill when:

- The task is domain modeling, tool operation, or stakeholder elicitation/approval; those have their own owners.
- The task is to execute the skill or its scripts; this skill reviews, it does not run the skill's code.
- The task is a one-off question answered by reading one file; use a lighter read-only path and record why no full assessment was needed.
- The task is to edit an approved production skill without a separate scoped change and owner approval; this skill assesses, it does not silently modify.

## 3. Scope and portability

- This skill is independent of any repository, other skill, agent profile, CI job, hook, or release workflow. Do not add references to paths, profiles, tools, or other skills outside the package.
- A skill package is a directory containing SKILL.md and optional scripts, references, and assets directories. References must be relative to the skill root and resolve from a copy of the skill alone.
- Every script and reference documented in SKILL.md must resolve from a skill-only copy. If a tool is genuinely external, declare it in compatibility and show the command from the skill root.
- Keep SKILL.md under 500 lines and 5,000 estimated tokens; move detail to references. Keep references one level deep. For any markdown file over 100 lines, include a TOC at the top.
- Scripts are run, not loaded; references are read on demand. State each reference's load trigger in the "Load when" table in section 12 so progressive disclosure is explicit.
- Use forward slashes and package-relative paths. Verify file access from a clean copy or archive of the skill's real directory, not only from the working tree.
- Authority order: Agent Skills specification (portable conformance), official vendor best practices (agentskills.io, Claude Code, GitHub Docs, Microsoft Learn), explicitly approved user policy, reproducible experiments, and session/repository conventions (context only).
- The portable contract is SKILL.md, the checker, its [dependency requirements](requirements.txt), and the references this SKILL.md names. Promotion, hook, and repository-tooling files are not part of that contract; do not invoke them from SKILL.md or count them as skill content.
- Existing hook registrations and any skill-local hook adapter are out of scope for a structural cleanup; defer hook behavior to its owner unless the task explicitly asks for it.

## 4. What it checks

1. **Frontmatter and name** — required Agent Skills reference validation with `skills-ref`, valid YAML, unique keys, name matches the parent directory, lowercase kebab 1–64, description non-empty and ≤1,024 characters, no recognizable XML tags (including simple attribute-bearing tags; see the heuristic limitation) or reserved names, non-vague name, and a use-when trigger.
2. **Line/token limits** — SKILL.md ≤500 physical lines and ≤5,000 estimated tokens (estimate labeled).
3. **Table of contents** — if SKILL.md or references/**.md >100 lines, a TOC heading (Table of Contents or Contents, optional colon) within the first 100 lines; link-style or plain-text entries resolve; every H2 appears, with duplicate headings listed distinctly.
4. **References and commands** — every Markdown link, inline-code file reference, and documented interpreter command path is package-relative, exists, has no `..` escape, is not absolute/home, and is not a Windows path; symlink escapes are BLOCKERs. URLs, mailto:, and #anchors are ignored.
5. **Script naming and integrity** — script file names and Python/shell function names are descriptive; every script is referenced or documented as an intentional internal helper; documented commands do not use absolute/home paths. `--skip-scripts` makes S06/S07 not_applicable.
6. **Reference depth and links** — references stay one level deep under `references/`; each depth-1 reference is linked from SKILL.md or flagged ADVISORY; reference-to-reference markdown links are MAJOR.
7. **Optional evaluation coverage** — with `--evals`, the file has a `cases` list with at least three cases and, when `models` is recorded, at least three distinct models; without `--evals`, S09 is not_applicable, never PASS.
8. **Self-test** — the `--self-test` boundary fixtures (28 cases) pass; a failure fails the verdict.
9. **Deterministic contract** — schema `skill-md-validation/2`, relative locations, no absolute `root` by default, stable summary counts including advisories, and `--fail-on blocker|major|minor|advisory|none|any` (default `any`).

See references/rules.md for the full algorithms, boundary cases, and non-goals. Script naming conformance (section 7) is enforced by S06 and is not one of S01–S05. Context cost, duplicate-heading display, and semantic quality are out of scope. Implementation details for S06–S09 are in `references/rules.md`.

## 5. Workflow

1. Resolve the candidate skill directory; do not rely on the current working directory or a repo-root path.
2. Run the checker from the skill directory or an absolute path:

```text
python3 scripts/validate_skill_md.py --skill <dir> --format json
```

3. Add `--evals <path>` when evaluating coverage (the path must resolve inside the skill root) and `--skip-scripts` for a SKILL.md-only gate, and `--fail-on <policy>` to choose the exit-code policy (`any` default, `blocker`, `major`, `minor`, `advisory`, `none`).
4. Capture the JSON verdict and summary; map each failure to its rule and a concrete fix. Check that S01–S09 are present or explicitly not_applicable with a reason.
5. Re-run after edits; confirm the self-test (28 cases) and boundary fixtures pass.
6. Before publication, copy the skill to an empty directory with its real directory name and run the documented command from inside the copy. A command that works only from the repository root or depends on an untracked file is a BLOCKER.
7. For multiple skills, treat each skill as its own gate: record a scope table (skill, verdict, failure counts), run the checker per target, and re-run every target from a clean archive of the exact head. Do not let one skill's findings gate another.

Copy this checklist into the review/plan response:

- [ ] Skill root and target scope recorded; no repo-root or current-directory assumptions.
- [ ] Checker run from the skill copy with `--format json`; S01-S09 present or N/A with reasons.
- [ ] Findings mapped to rule, severity, location, evidence, remediation, and verification.
- [ ] Edits scoped and behavior-preserving; self-test/boundary fixtures re-run.
- [ ] Clean-room/no-write and cross-root determinism pass; no new or modified files.
- [ ] Multiple targets run individually; one skill's findings do not gate another.
- [ ] Promotion/publication and semantic/quality checks are separate approvals.

For a bulk change, use plan-validate-execute: write the smallest plan/fixture, run it, validate the result, compare clean-room/determinism, then commit/promote only when every gate passes. Do not batch-fix multiple skills into one untracked change.

For an existing skill or production model you were not asked to change, report findings separately and gate only the target you were asked to change. Do not add a new check and then edit an existing model to make it pass; that is a separate scoped change with its own approval.

Expected outcome: a machine-readable verdict with one result per mandatory rule, explicit not-applicable reasons, severity separation, a stable schema/version, and a clear statement of what was not checked. Promotion and publication are outside this skill.

## 6. Finding format

Every actionable finding contains:

- Rule ID and severity (BLOCKER, MAJOR, MINOR, ADVISORY).
- Status (pass, fail, warn, not_applicable, error).
- Location (file and section/line).
- Evidence (observed value, count, or command output).
- Applicability (why it applies, or an explicit not-applicable reason).
- Rationale and authority (portable spec or vendor best practice).
- Proposed improvement and how to verify it.
- No content hash or Git revision binding is produced by this validator.

Structural findings are distinct from semantic judgments. Never convert a WARN into a PASS or a SKIP into a PASS.

A compact finding template:

```text
[FAIL:SEVERITY] S06 scripts/utils.py
  evidence: generic_file_name=utils.py
  fix: rename to validate_skill_md.py (behavior-preserving, dedicated commit)
  verify: re-run; expect S06 pass
```

The JSON report adds `schema_version`, `validator_version`, `root_name`, `results`, `summary` (including `advisories`), `ok`, and `exit_code`; use `--include-root` only for debugging because it makes output non-portable.

Deterministic checks: S01–S09 where applicable, including script naming, command paths, reference depth/links, and optional eval metadata. Manual/LLM checks: semantic quality, script behavior, real usage, model coverage quality, team feedback, terminology consistency, and time-sensitive content. A structural PASS is not approval for any of those.

## 7. Script naming

When reviewing executable scripts inside a skill, apply these standards:

- File names describe the script's specific action/domain (validate_schema.py, fetch_weather_forecast.sh), not generic names (script.py, utils.py, run.sh).
- Functions use verb_noun or action_target (parse_markdown_headers, not process or handle_data).
- Variables/parameters express intent, units, or state, not types; avoid single letters except trivial loop indices; avoid unexplained abbreviations (retry_timeout_seconds, not t or tmout).
- Booleans read as predicates (is_valid_skill_format, not valid or flag).
- Use the language's standard casing (snake_case for Python/Bash, camelCase for JS/TS).

If a script fails, report a Naming Violations list: original identifier, why it is unclear, and the exact semantic replacement. Keep renames in a dedicated commit with no behavior changes; if a rename is unsafe (public API, serialized name, or generated contract), document the reason and keep a compatibility alias only when required. See `references/naming-violations.md` for the common violation-to-replacement table; the full rubric is in this section.

S06 automates the file-name and Python/shell function-name portions of this rubric: generic file stems (`script`, `utils`, `util`, `run`, `misc`, `tmp`, `temp`) and generic function names (`process`, `handle`, `handle_data`, `check`, `run`, `execute`, `manage`, `helper`, `do`) are MAJOR. Variable, parameter, and boolean naming plus language-specific parsing limits remain a manual/LLM review unless the checker documents a narrower deterministic rule. The checker audits its own `scripts/validate_skill_md.py`; the old generic helper names `check` and `resolve` were renamed to `check_fixture` and `resolve_reference` so the tool passes its own S06.

Executable-code standards: the script must solve the structural problem rather than defer to Claude; handle missing or invalid inputs explicitly (JSON exit 2 with a readable reason); use named constants and documented dependencies rather than unexplained magic values; keep Windows paths out; document usage in `scripts/README.md`; and keep a validation loop (self-test, mutations, clean-room/determinism). The bundled checker follows these standards and audits itself.

## 8. Deterministic checker and exit codes

Single entry point (bundled under scripts/):

```text
python3 scripts/validate_skill_md.py --skill <dir> [--format json|text] [--self-test] [--strict-major] [--fail-on any|blocker|major|minor|advisory|none] [--skip-scripts] [--evals <path>] [--include-root]
```

Run it from the skill directory; the checker's limits are inline defaults or CLI flags, so the package works when copied without the repository. Exit codes: 0 pass; 1 BLOCKER(s), or MAJOR/MINOR under the selected `--fail-on` policy; 2 incomplete/error (missing skill, unreadable file, invalid `--evals`, internal failure, mandatory check not run); 3 no blockers but the selected policy has MAJOR/MINOR/ADVISORY findings needing disposition. Default `--fail-on any` preserves the old behavior: blocker 1, strict-major 1, other failures 3. `--strict-major` remains an alias for `--fail-on major`; `--skip-scripts` makes S06/S07 not_applicable; `--evals` makes S09 applicable; `--include-root` adds a non-portable absolute path for debugging.

The checker is deterministic, uses the dependencies listed in `requirements.txt`, never executes skill code, and does not write bytecode into a package. It scans links, inline code, and documented interpreter command paths in fenced blocks; symlink escapes are BLOCKERs. The default JSON omits absolute paths (`root_name` only), uses relative locations, includes `advisories`, and is byte-identical across copies. `--self-test` runs 28 boundary cases (100/101 lines, 499/500/501, duplicate keys, name mismatch, XML/reserved/vague/trigger, broken/escaped/absolute/Windows references, fenced commands, duplicate H2, plain TOCs, nested/unlinked references, generic scripts/functions, evals, and skip-scripts); a failing case fails S05. Token figures are estimates. Use a clean archive/copy for publication and record the scope table per skill.

Runtime and execution intent: run the checker, don't read it as a substitute; document "Run this" for commands and "See this" for references so execution intent is clear. Install the dependencies from `requirements.txt` in the same Python environment that runs the checker. Use package-relative forward-slash paths and verify access from a clean archive. For bulk changes, use plan-validate-execute: minimal plan/fixture, run, validate, clean-room/determinism, then commit/promote only when every gate passes.

## 9. Gotchas

- A dirty worktree or untracked reference can make a PASS non-publication-ready; run from `git archive` or a clean commit with the skill's real directory name.
- An unavailable validator dependency exits 2 with a JSON diagnostic and installation guidance.
- S04 aggregates per file: a BLOCKER suppresses that file's unresolved MAJORs; clear blockers and re-run before declaring clean.
- The checker scans documented command paths in fenced blocks, not every path-like token in every fenced block; run documented commands from a clean copy separately.
- The XML check is a bounded heuristic: it detects simple tags and tags with simple `=` attributes, but does not parse XML and may miss boolean attributes or quoted values containing spaces.
- Windows-style and absolute/home paths are non-portable; use forward slashes and package-relative paths.
- `--strict-major`/`--fail-on` changes whether a MAJOR yields 1 or 3; record the CI policy. ADVISORY findings still count toward `any` unless the policy excludes them.
- Secret scanners can flag command-word sets written as quoted literals; build them from a whitespace-split string, and never suppress a scanner to bypass a real finding.
- A structural PASS is not semantic validation, script-behavior proof, model-quality evidence, or promotion approval.
- Too many options is an anti-pattern: give a default and mention alternatives briefly. Match specificity to fragility; explain the why when variation is valid.
- Favor procedures over declarations: teach the reusable approach, with concrete output templates when a format is required.
- Time-sensitive content (dates, versions, deprecations) is a manual check; avoid it in SKILL.md or put it in an explicitly named old-patterns section.
- Execution intent must be explicit: "Run this script" versus "See this reference"; a reference is not loaded until needed.
- MCP tool references, if any, must be fully qualified (`Server:tool`); visual analysis, if any, must be explicit. This skill uses neither, so those are non-goals.
- Terminology and examples: use one term per concept and keep examples concrete; consistency and example relevance are manual checks.

## 10. Authoring checklist

| Vendor checklist item | Deterministic check | Manual/LLM check |
|---|---|---|
| Description specific, key terms, what/when | S01 length/format/XML/reserved/vague/trigger | Semantic specificity and fit |
| SKILL.md under 500 lines / 5,000 tokens | S02 | Context fit, moderate detail |
| Details in references, one level deep | S03/S08 | Progressive disclosure appropriateness |
| No time-sensitive information | None (optional ADVISORY only if proven) | Review dates and deprecations |
| Consistent terminology | None | Glossary/consistency review |
| Concrete examples | None | Example relevance |
| File references one level deep and linked | S04/S08 | Link relevance |
| Clear workflow steps and feedback loops | S05 self-test; S07 command paths | Workflow clarity |
| Scripts solve, do not defer | None | Script behavior/ownership |
| Explicit error handling, no voodoo constants | None | Code review |
| Required packages listed/verified | compatibility text; S09 metadata if supplied | Install/verification |
| Script documentation and naming | S06/S07 | Usage clarity |
| No Windows paths | S04/S07 | Cross-platform review |
| Validation/verification steps | S04/S07 | Critical-operation review |
| At least three evaluations, planned provider-neutral model labels | S09 with `--evals` (optional) | Model quality, real usage, team feedback |

Before sharing, use this checklist:

- [ ] Description is specific, includes key terms and what/when; name is non-vague and format-valid.
- [ ] SKILL.md is under 500 lines/5,000 tokens; references are one level deep and linked; progressive disclosure has load triggers.
- [ ] No time-sensitive content (or it is in an old-patterns section); terminology is consistent; examples are concrete.
- [ ] Workflow steps are clear; scripts solve rather than defer; error handling is explicit; no voodoo constants; packages are listed and verified; scripts are documented; no Windows paths; validation and feedback loops exist.
- [ ] At least three evaluations exist; planned provider-neutral model labels are named; real usage and team feedback (if applicable) were reviewed.
- [ ] Clean-room/no-write and determinism pass; S01-S09 pass or N/A; no absolute root; promotion/semantic checks are separate.

## 11. Evaluation and iteration

Build evals before extensive documentation; use representative tasks; record false positives/negatives; add a fixture for every new pitfall. The project ships an 8-case suite in `evals.yaml` with three provider-neutral model labels (`model-a`, `model-b`, `model-c`), plus grading guidance in `evals/rubric.md`.

The best-practices page describes an evaluation structure with `skills`, `query`, `files`, and `expected_behavior` per case. The YAML suite is the project-readable equivalent and uses the same fields:

```yaml
skills: [skill-quality-assurance]
models: [model-a, model-b, model-c]
cases:
  - id: C1
    query: example task
    files: []
    expected_behavior:
      - observable outcome and expected rule/severity
```

Run the checker with `--evals evals.yaml` to gate S09 metadata: at least three cases and three recorded provider-neutral model labels. S09 is not_applicable without `--evals`, never PASS. The suite's 8 cases cover S01, S03-S08, and clean-room/determinism; S02 and the 28-case self-test cover the rest. Keep model-quality, real-usage, and team-feedback review manual/LLM; CI can assert the suite metadata separately, but the suite is not a default structural gate for every skill.

### Test across models

Test with the models you plan to use:

| Model | What to check |
|---|---|
| Model A | Enough guidance without unnecessary steps; correct triggering |
| Model B | Clear, efficient instructions; correct rule mapping |
| Model C | Avoids over-explaining; applies structure without extra detail |

Record actual results in `evals/rubric.md`. If a model is not a planned target, say why and do not claim it was tested. MCP tool references, if any, must be fully qualified (`Server:tool`); image inputs, if any, must be analyzed explicitly. This skill uses neither, so those are non-goals.

### Refine from execution traces

Read traces, not only final outputs. Look for unexpected exploration, missed connections, overreliance on one section, ignored bundled files, false positives/negatives, and steps that can be cut. Feed all results — failures and passes — back into the suite, add a fixture or rubric row for every new pitfall, and re-run until the suite and clean-room/determinism checks stay green.

Run the suite on representative real tasks, not only synthetic fixtures. Ask teammates whether the skill activates when expected, instructions are clear, and something is missing; incorporate feedback in a scoped change and record it in this rubric or the task's review evidence. Use plan-validate-execute for bulk changes: minimal plan/fixture, run, validate, compare clean-room/determinism, then commit/promote only when every gate passes.

## 12. Non-goals and sources

### Load when

- `references/rules.md`: when you need exact S01-S09 algorithms, boundary cases, severity mapping, or non-goals.
- `references/output-examples.md`: when you need finding/JSON examples or the exit-code table.
- `scripts/README.md`: when you need CLI usage, exit-code/policy behavior, the JSON contract, or clean-room/determinism details.
- `references/naming-violations.md`: when renaming a script/function and need the violation-to-replacement table.
- `evals/rubric.md`: when you need grading criteria, the model matrix, or real-usage/team-feedback instructions.

Non-goals: domain semantics, tool operation, stakeholder elicitation, skill execution, script behavior/syntax, promotion/publication, hook integration, profiles, CI, Git revisions, content manifests, edit-mode manifests, cross-skill collision/overlap, security scanning, dependency justification, semantic model validation, MCP tool reference resolution, and visual analysis. Those belong to their own owners or to a separate repository harness. If a skill uses MCP, use fully qualified `Server:tool` names; if it accepts images, analyze them explicitly. This skill uses neither.

Sources: Agent Skills specification and best practices (agentskills.io), vendor skill authoring best practices, GitHub Docs agent skills, and Microsoft Learn agent skills. Use them for portable structure and authoring guidance; do not treat vendor-specific behavior as portable conformance.

References: [S01–S09 rule catalogue](references/rules.md), [output examples](references/output-examples.md), [evaluation rubric](evals/rubric.md), [evaluation suite](evals.yaml), and [`scripts/README.md`](scripts/README.md) for CLI, exit codes, schema, clean-room, and determinism details.