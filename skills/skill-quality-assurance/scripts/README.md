# validate_skill_md.py

Standalone structural checker for skill packages. It reads `SKILL.md` and `references/**/*.md`, audits optional `scripts/` content, and emits a deterministic JSON or text verdict. It never executes skill code and does not write bytecode into a package.

## Usage

```text
python3 scripts/validate_skill_md.py --skill <dir> [--format json|text] [--self-test] [--strict-major] [--fail-on any|blocker|major|minor|advisory|none] [--skip-scripts] [--evals <path>] [--include-root]
```

Run from the skill directory or pass an absolute/relative skill path. The package works when copied without the repository. S01 runs the pinned Agent Skills reference validator alongside the local frontmatter rules.

From the skill directory, install the dependencies into the Python 3.11+ environment that will run the checker:

```sh
python3 -m pip install -r requirements.txt
```

Install once to validate locally without network access. The checker returns JSON and exits 2 if a required dependency is unavailable.

## Exit codes and policy

- `0`: pass under the selected `--fail-on` policy.
- `1`: BLOCKER(s), or MAJOR/MINOR under the selected policy.
- `2`: incomplete/input error (missing skill, unreadable file, invalid `--format`/`--evals`, internal failure, mandatory check not run).
- `3`: no blockers under the selected policy, but findings need disposition.

`--fail-on any` (default) maps blocker 1, strict-major 1, and other failures 3. `--strict-major` is an alias for `--fail-on major`. `--fail-on none` returns 0 even with findings; use it for informational runs. `--skip-scripts` makes S06/S07 not_applicable. `--evals <path>` makes S09 applicable; the eval file must resolve inside the skill root, otherwise the CLI exits 2 as an input error. `--include-root` adds a non-portable absolute `root` for debugging; omit it for portable output.

The project's evaluation suite is `evals.yaml` (8 cases; three provider-neutral models `model-a`, `model-b`, `model-c`) with grading guidance in `evals/rubric.md`. S09 rejects vendor-specific model tiers such as `claude`/`haiku`/`sonnet`/`opus`; run `--evals evals.yaml` to exercise the metadata rule; S09 is not_applicable without `--evals`, never PASS. The suite is not a default structural gate for every skill.

## JSON contract

Schema: `skill-md-validation/2`. Default JSON includes `schema_version`, `validator_version`, `root_name`, `results`, `summary` (including `advisories`), `ok`, and `exit_code`. It omits absolute `root`; locations are relative to the skill root. `--include-root` adds it for debugging only.

Each result has `rule`, `severity`, `status`, `applicable`, `location`, `evidence`, `rationale`, `remediation`, and `verification`. S05 may include a `cases` array. Severity values are `BLOCKER`, `MAJOR`, `MINOR`, `ADVISORY`; status values are `pass`, `fail`, `warn`, `not_applicable`, `error`.

## Self-test and determinism

`--self-test` runs 28 boundary fixtures and returns a fail if any case does not match its expected rule/status. The checker is deterministic: the same input and options produce byte-identical JSON across roots when the default omits `root`; `--include-root` is intentionally non-portable. Run with `PYTHONDONTWRITEBYTECODE=1` or `python -B` to avoid writing bytecode into a copied package. A clean-room run from `git archive` or a copy with the skill's real directory name must exit 0 with S01–S09 pass/not_applicable and no new files.

## Scope

The checker covers S01–S09: frontmatter/name/description, line/token limits, table of contents, package-relative references and documented command paths, boundary self-test, script/function naming, script/command integrity, reference depth/link completeness, and optional evaluation metadata. It does not execute skill code, validate script behavior or syntax, check domain semantics, security, dependencies, or promote/publish a skill. Structural PASS is not semantic or behavioral approval.