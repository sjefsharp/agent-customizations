---
name: skill-quality-assurance
description: Check SKILL.md structure and script naming.
license: MIT
compatibility: Requires Python 3.10+ and PyYAML.
metadata:
  version: "1.1.0"
---

# Skill Quality Assurance

`skill-quality-assurance` checks a skill package's SKILL.md for structural quality: line limits, table-of-contents completeness/accuracy, and package-relative references. It is a standalone, repository-agnostic reviewer. It does not execute skill code, validate domain semantics, publish, hook into a tool runtime, or bind Git revisions.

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
- [9. Non-goals and sources](#9-non-goals-and-sources)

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
- Authority order: Agent Skills specification (portable conformance), official vendor best practices (agentskills.io, Claude Code, GitHub Docs, Microsoft Learn), explicitly approved user policy, reproducible experiments, and session/repository conventions (context only).
- The portable contract is SKILL.md, the checker, and the references this SKILL.md names. Promotion, hook, and repository-tooling files are not part of that contract; do not invoke them from SKILL.md or count them as skill content.
- Existing hook registrations and any skill-local hook adapter are out of scope for a structural cleanup; defer hook behavior to its owner unless the task explicitly asks for it.

## 4. What it checks

1. **Frontmatter and name** — valid YAML, unique keys, name matches the parent directory, lowercase kebab 1–64, description non-empty and ≤1,024 characters.
2. **Line/token limits** — SKILL.md ≤500 physical lines and ≤5,000 estimated tokens (estimate labeled).
3. **Table of contents** — if SKILL.md or references/*.md >100 lines, a TOC heading within the first 100 lines; every TOC entry resolves to a heading; every H2 heading appears in the TOC.
4. **References** — every Markdown link and inline-code file reference is package-relative, exists, has no .. escape, and is not absolute/home; URLs, mailto:, and #anchors are ignored.
5. **Self-test** — the --self-test boundary fixtures pass; a failure fails the verdict.

See references/rules.md for the full algorithms, boundary cases, and non-goals. Script naming conformance (section 7) is a separate audit and is not one of S01–S05. Context cost and duplicate-heading checks are out of scope.

## 5. Workflow

1. Resolve the candidate skill directory; do not rely on the current working directory or a repo-root path.
2. Run the checker from the skill directory or an absolute path:

```text
python3 scripts/validate_skill_md.py --skill <dir> --format json
```

3. Capture the JSON verdict and summary; map each failure to its rule and a concrete fix.
4. Re-run after edits; confirm the self-test and boundary fixtures pass.
5. Before publication, copy the skill to an empty directory and run the documented command from inside the copy. A command that works only from the repository root is a BLOCKER.

For an existing skill or production model you were not asked to change, report findings separately and gate only the target you were asked to change. Do not add a new check and then edit an existing model to make it pass; that is a separate scoped change with its own approval.

Expected outcome: a machine-readable verdict with one result per mandatory rule, explicit not-applicable reasons, severity separation, and a clear statement of what was not checked. Promotion and publication are outside this skill.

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

## 7. Script naming

When reviewing executable scripts inside a skill, apply these standards:

- File names describe the script's specific action/domain (validate_schema.py, fetch_weather_forecast.sh), not generic names (script.py, utils.py, run.sh).
- Functions use verb_noun or action_target (parse_markdown_headers, not process or handle_data).
- Variables/parameters express intent, units, or state, not types; avoid single letters except trivial loop indices; avoid unexplained abbreviations (retry_timeout_seconds, not t or tmout).
- Booleans read as predicates (is_valid_skill_format, not valid or flag).
- Use the language's standard casing (snake_case for Python/Bash, camelCase for JS/TS).

If a script fails, report a Naming Violations list: original identifier, why it is unclear, and the exact semantic replacement. Keep renames in a dedicated commit with no behavior changes; if a rename is unsafe (public API, serialized name, or generated contract), document the reason and keep a compatibility alias only when required. See `references/naming-violations.md` for the common violation-to-replacement table; the full rubric is in this section.

## 8. Deterministic checker and exit codes

Single entry point (bundled under scripts/):

```text
python3 scripts/validate_skill_md.py --skill <dir> [--format json|text] [--self-test] [--strict-major]
```

Run it from the skill directory; the checker's limits are inline defaults or CLI flags, so the package works when copied without the repository. Exit codes: 0 pass; 1 BLOCKER(s) (or MAJOR under --strict-major); 2 incomplete/error (missing skill, unreadable file, internal failure, mandatory check not run); 3 no blockers but MAJOR/MINOR findings need disposition.

The checker is deterministic, uses Python plus PyYAML (documented dependency; exit 2 if unavailable), never executes skill code, and does not write bytecode into a package. Its reference scan covers inline code and links, not fenced command blocks; run documented commands from a skill-only copy to verify those. The --self-test suite proves boundary fixtures (100/101 lines, 499/500/501, duplicate keys, name mismatch, broken references, path escapes); a failing self-test fails the verdict. Token figures are estimates.

## 9. Non-goals and sources

Non-goals: domain semantics, tool operation, stakeholder elicitation, skill execution, promotion/publication, hook integration, profiles, CI, Git revisions, content manifests, edit-mode manifests, cross-skill collision/overlap, security scanning, dependency justification, and script syntax. Those belong to their own owners or to a separate repository harness.

Sources: Agent Skills specification and best practices (agentskills.io), Claude Code skill authoring best practices, GitHub Docs agent skills, and Microsoft Learn agent skills. Use them for portable structure and authoring guidance; do not treat vendor-specific behavior as portable conformance.

References: references/rules.md for S01–S05 algorithms, boundary cases, and non-goals.