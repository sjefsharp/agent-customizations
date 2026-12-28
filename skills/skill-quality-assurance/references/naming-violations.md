# Naming violations

Use this table when auditing executable scripts inside a skill. Report the original identifier, why it is unclear, and the exact semantic replacement. Keep renames behavior-preserving and in a dedicated commit.

| Original | Why it is unclear | Exact replacement |
|---|---|---|
| script.py, utils.py, run.sh | Generic; no action or domain | validate_skill_md.py, fetch_weather_forecast.sh |
| `check()`, `process()`, `handle_data()` | Generic verb; no object or result | `validate_skill_name()`, `parse_skill_frontmatter()`, `render_report()` |
| `data`, `text`, `result`, `item`, `value` | Type-ish or no intent | `skill_markdown`, `markdown_text`, `report_document`, `list_item`, `matched_value` |
| `ok`, `valid`, `clean`, `complete` | Not predicate prefixes | `is_valid`, `passes`, `is_clean`, `is_complete` |
| `t`, `tmout`, `fm`, `root`, `path` | Single letter or unexplained abbreviation | `token`, `retry_timeout_seconds`, `frontmatter`, `skill_root`, `file_path` |
| `check()`/`resolve()` in tooling | Generic verbs; ambiguous object/action | `check_fixture()`, `resolve_reference()`; keep a public alias only when a contract requires it |
| Mixed casing | Violates the language convention | `snake_case` for Python/Bash; `camelCase` for JS/TS |

Rules:

- Names describe the action or domain; booleans read as predicates with `is_`, `has_`, `can_`, or `should_`.
- S06 automates file stems and Python/shell function names; variable, parameter, boolean, and language-specific parsing remain manual/LLM unless a deterministic rule is added.
- Keep renames in a dedicated commit; do not mix behavior changes into a rename.
- If a name is a public API, serialized name, or generated contract, document the reason and keep a compatibility alias only when required.
- A long unambiguous name beats a short name that needs a comment.
