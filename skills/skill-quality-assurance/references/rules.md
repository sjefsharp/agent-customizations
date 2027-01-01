# Rule catalogue — skill-quality-assurance

This reference is the authority for the structural rules S06–S09. It covers this skill only; S01–S05 are summarized in SKILL.md section 4, not duplicated here. Script naming conformance is enforced by S06; command/reference integrity by S07; reference depth/links by S08; and optional evaluation metadata by S09.

Authority: Agent Skills specification and best practices, vendor skill authoring best practices, and platform guidance on scripts. The rules are structural; they do not validate domain semantics or approve a skill.

## Table of Contents

- [S01 Frontmatter, name, and description](#s01-frontmatter-name-and-description)
- [S02 SKILL.md line and token budget](#s02-skillmd-line-and-token-budget)
- [S03 Table of contents for long markdown files](#s03-table-of-contents-for-long-markdown-files)
- [S04 Package-relative references](#s04-package-relative-references)
- [S05 Boundary self-test](#s05-boundary-self-test)
- [Source → rule map](#source--rule-map)
- [S06 Script and function naming](#s06-script-and-function-naming)
- [S07 Script and command integrity](#s07-script-and-command-integrity)
- [S08 Reference depth and link completeness](#s08-reference-depth-and-link-completeness)
- [S09 Optional evaluation coverage](#s09-optional-evaluation-coverage)
- [Non-goals](#non-goals)

## Source → rule map

| Source / requirement | Disposition |
|---|---|
| agentskills.io: real expertise, execute-then-refine, false positives/misses | Manual/LLM process; S05 self-test fixtures |
| agentskills.io: context budget, coherent units, moderate detail, progressive disclosure | S02/S03/S08 structural checks; documentation review for scope |
| agentskills.io: defaults-not-menus, procedures-over-declarations, gotchas, templates, checklists | Documentation in SKILL.md; not a deterministic rule |
| agentskills.io: scripts solve, do not defer; utility scripts; verifiable intermediate outputs; dependencies; runtime; MCP references; do not assume tools | S06/S07 for naming, references, and documented command paths; script behavior/syntax/dependencies remain manual or separate owners |
| agentskills.io: Windows paths, too many options, vague names, missing triggers | S01/S04 deterministic checks; style/menu heuristics remain manual/LLM |
| agentskills.io: evaluation/iteration, model coverage, real usage, team feedback | S09 optional metadata when `--evals` is supplied; model quality/real usage/team feedback manual/LLM |
| Vendor best practices: concision, degrees of freedom, testing with all models | S02/S09 metadata/manual; model behavior not gated |
| Vendor best practices: naming conventions, descriptions, progressive disclosure | S01/S03/S08 |
| Vendor best practices: workflows/feedback loops, content guidelines, common patterns, evaluation/iteration | S05 self-test, S07 command integrity, S09 metadata; the rest manual/LLM |
| Vendor best practices: executable code, technical notes, checklist | S04/S05/S06/S07/S09; checklist mapping is in SKILL.md section 10 |

## S06 Script and function naming

- Check: every scripts/**/*.py file stem and every Python `FunctionDef`/`AsyncFunctionDef` name; conservative shell `function NAME`/`NAME()` patterns; heuristic JS/TS function/const/method names. Generic file stems (`script`, `utils`, `util`, `run`, `misc`, `tmp`, `temp`) and generic function names (`process`, `handle`, `handle_data`, `check`, `run`, `execute`, `manage`, `helper`, `do`) are MAJOR. Variable, parameter, boolean, and language-specific parsing limits remain manual/LLM unless a narrower deterministic rule is documented.
- Severity: MAJOR.
- Algorithm: use `ast` for Python; regex/AST-like heuristics for shell and JS/TS; skip vendored/generated code only when documented; `--skip-scripts` makes S06 not_applicable.
- Boundaries: `scripts/utils.py`; `def process(data)`; `def validate_fixture_markdown(text)`; shell `function check`; `--skip-scripts`.
- Example: a generic script or function fails S06 MAJOR; descriptive names pass. The checker’s own helpers are `check_fixture`/`resolve_reference`, not generic `check`/`resolve`.

## S07 Script and command integrity

- Check: every script under scripts/ with a recognized extension is referenced from SKILL.md or a reference Markdown file, or explicitly documented as an intentional internal helper (ADVISORY); documented interpreter commands use package-relative paths; absolute/home commands are MAJOR; S04 owns Windows/outside-root BLOCKERs to avoid duplicate canonical severities.
- Severity: ADVISORY for an unreferenced script; MAJOR for a non-portable command path; not_applicable when `--skip-scripts` or no scripts.
- Algorithm: scan Markdown links/inline code for script paths; scan fenced interpreter commands for known extensions; classify portable vs non-portable; keep one canonical severity per condition.
- Boundaries: unreferenced `scripts/internal_helper.py`; fenced `python /usr/local/bin/tool.py`; referenced `scripts/validate_fixture.py`; `--skip-scripts`.
- Example: an unreferenced helper is ADVISORY; an absolute command path is MAJOR; a descriptive, referenced script passes.

## S08 Reference depth and link completeness

- Check: references/**/*.md deeper than one level is MAJOR; a depth-1 reference not linked from SKILL.md is ADVISORY; a Markdown-to-Markdown link between reference files is MAJOR; URLs, anchors, and non-Markdown assets are ignored; symlink escapes remain S04 BLOCKERs.
- Severity: MAJOR for depth/cross-links; ADVISORY for an unlinked depth-1 reference.
- Algorithm: compute depth under references/; check SKILL.md links/inline paths; scan reference-to-reference .md links; ignore non-Markdown targets.
- Boundaries: `references/sub/deep.md`; `references/unlinked.md`; `references/a.md` linking `references/b.md`; SKILL.md linking `references/guide.md`.
- Example: a nested reference or reference-to-reference link fails S08 MAJOR; an unlinked depth-1 reference is ADVISORY; a single linked reference passes.

## S09 Optional evaluation coverage

- Check: with `--evals`, a YAML/JSON file with a `cases` list of at least three cases and, when `models` is recorded, at least three distinct models. The project's evaluation suite uses 8 cases and three recorded provider-neutral model labels (for example, `model-a`/`model-b`/`model-c`). Missing `models` is ADVISORY; fewer than three cases or fewer than three recorded models is MAJOR. The S09 check rejects model names that identify a specific vendor tier (for example, `claude`/`haiku`/`sonnet`/`opus`); it accepts provider-neutral labels. Without `--evals`, S09 is not_applicable, never PASS. Missing/unreadable/invalid eval input exits 2 as an input error, not a skill defect.
- Severity: MAJOR for case/model coverage deficits; ADVISORY for missing model metadata; not_applicable when evals are not supplied.
- Algorithm: load YAML/JSON; require a `cases` list; optionally require `models`; require provider-neutral labels and reject vendor-specific model tiers; ignore malformed structure as an input error (exit 2).
- Boundaries: no `--evals`; two cases; four cases with three models; missing `models`; the project evaluation suite (8 cases/3 provider-neutral models); missing file; invalid YAML; external eval path outside the skill root (exit 2).
- Example: the project evaluation suite passes S09; a two-case file fails S09 MAJOR; a four-case/three-model file passes; no `--evals` yields S09 not_applicable.

Severity: BLOCKER = objective portable conformance failure; MAJOR = material quality or portability defect needing disposition; MINOR = guidance/hygiene; ADVISORY = observation. The 500-line, 5,000-token, and 100-line TOC rules are enforced here: 500+ lines and missing/incomplete TOCs are BLOCKER; token-only overflow is MAJOR.

Counting conventions:

- Physical lines: splitlines count; a trailing newline does not add a line; TOC start is 1-indexed.
- TOC: must start within the first 100 physical lines; completeness is measured against H2 headings, excluding the TOC heading itself; anchors are compared after collapsing hyphen runs.
- Tokens: estimate only — whitespace tokens × 1.35, rounded (whitespace-estimate v1); not a tokenizer measurement and must be labeled an estimate.

## S01 Frontmatter, name, and description

- Check: frontmatter passes the [Agent Skills reference validator](https://agentskills.io/specification#validation) and the local rules for unique YAML keys, directory-matching kebab-case names, and bounded, non-empty descriptions.
- Severity: BLOCKER.
- Algorithm: check the local frontmatter rules and run the pinned `skills-ref` package validator before recording S01 as passed. Upstream findings are BLOCKERs.
- Boundaries: duplicate key, missing fence, non-mapping frontmatter, uppercase/space/dot name, name/directory mismatch, 1,024 vs 1,025 description characters.
- Example: name my-skill in directory my-skill passes; name My Skill or name wrong-name in directory my-skill fails.

## S02 SKILL.md line and token budget

- Check: SKILL.md is at most 500 physical lines and about 5,000 estimated tokens.
- Severity: BLOCKER for more than 500 lines; MAJOR for more than 5,000 estimated tokens.
- Algorithm: count lines with splitlines; count tokens with count_tokens_estimate (whitespace words × 1.35, rounded).
- Boundaries: 499/500/501 lines; token estimate around 5,000; trailing newline does not add a line.
- Example: a 501-line SKILL.md fails S02 as BLOCKER; a 500-line file passes unless its token estimate exceeds 5,000.

## S03 Table of contents for long markdown files

- Check: SKILL.md and each references/**.md file longer than 100 lines has a TOC heading (Table of Contents or Contents, optional colon) within the first 100 lines; link-style or plain-text entries resolve; every H2 heading appears, with duplicate headings listed distinctly.
- Severity: BLOCKER.
- Algorithm: locate the TOC heading; parse link entries `[text](#anchor)` and plain entries with the same slugger; treat the entry list as contiguous — the first blank line after the entries, or a non-entry line, ends the TOC, so following content bullets are not entries; use mapped duplicate slugs for H2 coverage; scan references recursively.
- Boundaries: 100/101 lines; TOC at line 100 vs 101; missing entry; unresolved anchor; duplicate heading slugs; plain-text entries; `Contents:` heading; TOC after line 100; nested reference file.
- Example: a 101-line file with a Body H2 and a Body TOC entry passes; a 101-line file missing More from the TOC, pointing to a nonexistent anchor, or listing only one of two duplicate Setup headings fails S03.

## S04 Package-relative references

- Check: every Markdown link, inline-code file reference, and documented interpreter command path in SKILL.md and references/**.md is package-relative, exists, has no `..` that leaves the skill root (a non-escaping `..` is allowed), is not absolute/home-relative, and is not a Windows path. Symlink escapes are BLOCKERs. URLs and anchor-only links are ignored.
- Severity: BLOCKER for `..` that escapes the root, absolute/home paths, Windows paths, or paths outside the skill root/symlink escape; MAJOR for unresolved relative paths and documented command paths.
- Algorithm: resolve each target against the containing markdown file; allow `..` that stays inside the skill root and reject escapes/absolute paths; scan fenced blocks for `python|bash|sh|node|deno|bun` plus a known script extension; skip flags, placeholders, and non-path commands.
- Boundaries: broken relative file, ../../etc/passwd, /etc/passwd, ~/file, missing missing.md, valid references/rules.md, valid parent-relative `../scripts/tool.py` from a reference file, `scripts\guide.md`, fenced `python scripts/missing.py`, fenced `python --version`, symlink to /etc/passwd.
- Example: a link or inline code to references/rules.md passes when the file exists; missing.md, ../../etc/passwd, /etc/passwd, ~/file, a Windows path, or a symlink escape fails S04 as MAJOR or BLOCKER respectively; a non-escaping `../scripts/tool.py` from a reference file passes.

## S05 Boundary self-test

- Check: the script's embedded boundary fixtures produce the expected S01–S09 statuses; the suite has 31 cases.
- Severity: BLOCKER when --self-test is used.
- Algorithm: run each fixture through evaluate_skill, compare the expected rule/status, include per-case details, and aggregate pass/fail.
- Boundaries: each fixture case; missing fixture; unexpected status; self-test with --skip-scripts or --evals.
- Example: a 501-line fixture with a complete TOC must fail S02 and pass S03; a generic scripts/utils.py fixture must fail S06.

## Non-goals

This catalogue does not check domain semantics, executable behavior, promotion, publication, hooks, security, dependencies, activation triggers, or cross-skill overlap. It is a structural gate, not approval.