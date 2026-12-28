# Rule catalogue — skill-quality-assurance

This reference is the authority for the structural rules S01–S05. It covers this skill only. Script naming conformance is a separate audit in SKILL.md section 7.

Authority: Agent Skills specification and best practices, Claude Code skill authoring best practices, and platform guidance on scripts. The rules are structural; they do not validate domain semantics or approve a skill.

Severity: BLOCKER = objective portable conformance failure; MAJOR = material quality or portability defect needing disposition; MINOR = guidance/hygiene; ADVISORY = observation. The 500-line, 5,000-token, and 100-line TOC rules are enforced here: 500+ lines and missing/incomplete TOCs are BLOCKER; token-only overflow is MAJOR.

Counting conventions:

- Physical lines: splitlines count; a trailing newline does not add a line; TOC start is 1-indexed.
- TOC: must start within the first 100 physical lines; completeness is measured against H2 headings, excluding the TOC heading itself; anchors are compared after collapsing hyphen runs.
- Tokens: estimate only — whitespace tokens × 1.35, rounded (whitespace-estimate v1); not a tokenizer measurement and must be labeled an estimate.

## S01 Frontmatter, name, and description

- Check: YAML frontmatter parses with unique keys; name matches the parent directory; name is lowercase kebab-case, 1–64 characters; description is a non-empty string ≤1,024 characters.
- Severity: BLOCKER.
- Algorithm: parse with a duplicate-key-aware loader; compare name to the directory; apply regex and length checks.
- Boundaries: duplicate key, missing fence, non-mapping frontmatter, uppercase/space/dot name, name/directory mismatch, 1,024 vs 1,025 description characters.
- Example: name my-skill in directory my-skill passes; name My Skill or name wrong-name in directory my-skill fails.

## S02 SKILL.md line and token budget

- Check: SKILL.md is at most 500 physical lines and about 5,000 estimated tokens.
- Severity: BLOCKER for more than 500 lines; MAJOR for more than 5,000 estimated tokens.
- Algorithm: count lines with splitlines; count tokens with count_tokens_estimate (whitespace words × 1.35, rounded).
- Boundaries: 499/500/501 lines; token estimate around 5,000; trailing newline does not add a line.
- Example: a 501-line SKILL.md fails S02 as BLOCKER; a 500-line file passes unless its token estimate exceeds 5,000.

## S03 Table of contents for long markdown files

- Check: SKILL.md and each references/*.md file longer than 100 lines has a TOC heading (Table of Contents or Contents) within the first 100 lines; every TOC entry resolves to a heading; every H2 heading appears in the TOC.
- Severity: BLOCKER.
- Algorithm: locate the TOC heading; parse bullet/number entries with anchors; slugify headings; compare entries and H2 coverage, excluding the TOC heading.
- Boundaries: 100/101 lines; TOC at line 100 vs 101; missing entry; unresolved anchor; duplicate heading slugs; TOC after line 100.
- Example: a 101-line file with a Body H2 and a Body TOC entry passes; a 101-line file missing More from the TOC or pointing to a nonexistent anchor fails S03.

## S04 Package-relative references

- Check: every Markdown link and inline-code file reference in SKILL.md and references/*.md is package-relative, exists, does not contain .. or escape the skill root, and is not absolute/home-relative. URLs and anchor-only links are ignored.
- Severity: BLOCKER for .., absolute/home paths, or paths outside the skill root; MAJOR for unresolved relative paths.
- Algorithm: resolve each target against the containing markdown file; reject escapes/absolute paths; check existence.
- Boundaries: broken relative file, ../../etc/passwd, /etc/passwd, ~/file, missing missing.md, valid references/rules.md.
- Example: a link or inline code to references/rules.md passes when the file exists; a reference to missing.md or ../../etc/passwd fails S04 as MAJOR or BLOCKER respectively.

## S05 Boundary self-test

- Check: the script's embedded boundary fixtures produce the expected S01–S04 statuses.
- Severity: BLOCKER when --self-test is used.
- Algorithm: run each fixture through evaluate_skill, compare the expected rule/status, and aggregate pass/fail.
- Boundaries: each fixture case; missing fixture; unexpected status.
- Example: a 501-line fixture with a complete TOC must fail S02 and pass S03.

## Non-goals

This catalogue does not check domain semantics, executable behavior, promotion, publication, hooks, security, dependencies, activation triggers, or cross-skill overlap. It is a structural gate, not approval.