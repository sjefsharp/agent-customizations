# Tooling: CUE, Validation, Derivation, and Vale

This reference describes the optional toolchain for project vocabulary and
naming checks. The canonical source remains the project vocabulary file; all
generated artifacts are derived and reproducible.

## 1. Layout

```text
ubiquitous-language/
  schemas/
    vocabulary.cue              # CUE schema/constraints
    vocabulary.schema.json      # generated/editor-support JSON schema (optional)
  scripts/
    validate-vocabulary.py     # structural, uniqueness, refs, scope, approval
    export-vocabulary.py       # derive glossary.md, JSON, Vale vocabulary/rules
    validate-naming.py         # scoped naming detection (Python AST + patterns)
  assets/
    vocabulary-template.yaml
    terminology-template.md
  vale/
    .vale.ini
    Terminology/ambiguous/<slug>.yml     # generated from ambiguous entries
    config/vocabularies/project/
      accept.txt                # generated preferred terms/aliases (not ambiguous terms)
      reject.txt                # generated deprecated terms
  hooks/
    ddd_policy.py               # optional Hermes pre_verify shell adapter
  tests/
    fixtures/...
    run-tests.py
```

Project usage:

```text
<project>/
  vocabulary.yaml              # authoritative, project-owned
  docs/glossary.md             # generated
  vale/config/vocabularies/project/{accept,reject}.txt  # generated
  naming-exceptions.yaml       # optional, reviewed
```

## 2. CUE schema

`cue` is used when installed. The schema is a CUE file with top-level fields
that constrain the data:

```text
version: int
contexts: [...#Context]
concepts: [...#Concept]

#Concept: {
  id: string
  term: string
  definition: string
  context: string
  status: "approved" | "provisional" | "deprecated"
}
```

Run:

```sh
cue vet schemas/vocabulary.cue vocabulary.yaml
```

CUE validates structure, types, enums, and simple constraints. It does not
provide list uniqueness or arbitrary cross-file reference resolution by
itself; the Python validator handles those and emits actionable diagnostics.
If CUE is unavailable, the Python validator can run in a degraded mode that
reports CUE as skipped (not passed) and still performs its checks. Do not
translate a skipped CUE check into PASS. The schema file intentionally carries
no comments per repository policy; this section is its documentation.

## 3. Python vocabulary validator

`validate-vocabulary.py` performs:

- parse and required fields/types/status/context scope;
- unique `id` across the vocabulary;
- unique preferred term per context (case-insensitive policy);
- valid context references (declared contexts or `Cross-context`);
- resolution of `deprecated_by`, `related`, and `context_map` targets;
- deprecated entries require a resolvable replacement;
- approved entries require provenance and approval reference/date;
- provisional entries are labeled and not treated as approved;
- alias duplicates and placeholder/TODO detection;
- optional context-specific term differences and cross-context mappings.

Output: human-readable diagnostics with file/line/ID, plus a machine-readable
JSON summary when requested. Exit non-zero on errors; warnings do not fail by
default unless `--strict` is used. SKIP/UNVERIFIED is reported distinctly and
never counted as PASS.

## 4. Derivation/export

`export-vocabulary.py` reads the authoritative YAML and writes:

- `glossary.md` (human-readable, grouped by context, with status/provenance);
- `vocabulary.json` (machine-readable export for tooling, derived);
- Vale `accept.txt` (preferred terms and aliases) and `reject.txt` (deprecated
  terms) from the canonical data;
- a Vale ambiguous-terms rule from entries marked ambiguous.

The generator is deterministic: same input and version produce the same output
(no timestamps in generated content, or timestamps isolated to a separate
metadata field). It never edits the canonical YAML. Regenerate after vocabulary
changes and review generated diffs.

## 5. Vale

Vale is used for prose terminology, not as a programming-language parser.

Configuration:

```ini
# When the config is the shipped <project>/vale/.vale.ini, styles are relative
# to that file, so the path is ".":
StylesPath = .
MinAlertLevel = suggestion

[*.md]
BasedOnStyles = Vale, Terminology
Vocab = project
```

Vale vocabulary layout (with the shipped `StylesPath = .` config in `vale/`):

```text
vale/Terminology/ambiguous/<slug>.yml     # generated from ambiguous entries
vale/config/vocabularies/project/accept.txt
vale/config/vocabularies/project/reject.txt
```

- `accept.txt`: accepted preferred terms/aliases; `Vale.Terms` enforces the
  preferred spelling/case and offers a fix. Ambiguous terms are deliberately
  excluded here so they remain visible to the ambiguous rules.
- `reject.txt`: deprecated/rejected terms; `Vale.Avoid` reports them.
- `Terminology/ambiguous/<slug>.yml`: existence rules with `vocab: false` for
  ambiguous terms, with a message requiring qualification or a scoped term.
  Generate from the canonical `ambiguous` entries.
- Run Vale on documentation/markdown only by default; do not use it as a code
  parser or to flag code identifiers.
- `Vale.Terms` is case-sensitive by design. Use suggestion level and scoped
  vocabularies to limit noise; record accepted exceptions.

```sh
vale --config vale/.vale.ini docs/ GLOSSARY.md
```

Trade-offs: `Vale.Terms` can flag legitimate case/variant use in prose. Use
suggestion level and scoped vocabularies to limit noise; record accepted
exceptions. Vale cannot prove that a term is semantically correct or that an
ambiguous use is actually wrong.

## 6. Naming validator

`validate-naming.py` scopes checks to selected files and languages. It uses
Python's `ast` for Python and conservative patterns for other languages, with
explicit limitations.

```sh
python3 scripts/validate-naming.py path/to/src --config naming-exceptions.yaml
```

It reports generic/numbered identifiers, placeholder verbs, and configured
convention violations. It supports allow/exception entries with reasons. It
does not rename automatically and does not prove semantic quality. Parse errors
fail closed for Python; unsupported languages are reported as scanned with
limitations, not silently passed.

## 7. Direct CLI, hooks, and CI

Use the same commands in direct validation, hooks, and CI where practical:

```sh
cue vet schemas/vocabulary.cue vocabulary.yaml
python3 scripts/validate-vocabulary.py vocabulary.yaml --json report.json
python3 scripts/export-vocabulary.py vocabulary.yaml --out generated
python3 scripts/validate-naming.py src --config naming-exceptions.yaml
vale --config vale/.vale.ini docs/
```

Hooks should call these scripts with a timeout and return actionable diagnostics.
A hook error (missing tool, timeout, crash) is distinct from a validation FAIL.
Do not let a skipped CUE or validator run count as PASS. CI should use the same
entrypoints and artifact reports, and must not silently skip checks.

## 8. Dependencies and maintenance

Prefer existing tools: CUE, Vale, Python standard library, and language
toolchains. Add dependencies only when justified. Keep validators dependency-free
where possible. Pin versions in documentation/CI for reproducibility. Record
tool versions and command outputs in evaluation evidence. If a tool is
unavailable, report SKIP/UNVERIFIED and the limitation; do not substitute a
plausible result.