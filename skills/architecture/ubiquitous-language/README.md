# Ubiquitous Language — Skill

Operational methodology and tooling for domain vocabulary, terminology
evolution, and naming validation. This skill is methodology, not a project
glossary. Each project owns its authoritative vocabulary file.

## Quick start

Run validators and the exporter from the project directory. Data files, naming
exceptions, report destinations, and generated files must stay inside that
directory. The vocabulary validator also accepts the schema bundled with the
skill. Use `DDD_UL_PROJECT_ROOT` to configure the optional Hermes hook for a
specific project when the hook process starts elsewhere.

1. Put the canonical vocabulary in the project, for example `vocabulary.yaml`.
   Use `assets/vocabulary-template.yaml` as the shape.
2. Validate it with CUE and the Python validator:

   ```sh
   cue vet schemas/vocabulary.cue vocabulary.yaml
   python3 scripts/validate-vocabulary.py vocabulary.yaml \
     --schema schemas/vocabulary.cue --require-cue
   ```

3. Derive the human-readable glossary and Vale vocabulary/rules:

   ```sh
   python3 scripts/export-vocabulary.py vocabulary.yaml --out .
   python3 scripts/export-vocabulary.py vocabulary.yaml --out . --check
   ```

4. Lint documentation prose with Vale (using the generated vocabulary):

   ```sh
   vale --config vale/.vale.ini docs/
   ```

5. Check identifiers in scoped source files:

   ```sh
   python3 scripts/validate-naming.py src/ --config naming-exceptions.yaml
   ```

6. Run the deterministic evaluation:

   ```sh
   python3 test/run-tests.py
   ```

## Files

- `schemas/vocabulary.cue` — CUE structural/type/enum constraints.
- `scripts/validate-vocabulary.py` — uniqueness, references, scope, approval,
  provenance, deprecated replacements, and placeholders. SKIP is never PASS.
- `scripts/export-vocabulary.py` — deterministic derivation of `glossary.md`,
  `vocabulary.json`, Vale accept/reject lists, and ambiguous rules.
- `scripts/validate-naming.py` — scoped naming detection (Python AST plus
  conservative lexical scans with explicit limitations).
- `hooks/ddd_policy.py` — native Hermes `pre_verify` hook that blocks changes
  when the canonical validators fail or cannot execute.
- `test/` — fixtures, deterministic runner, results, and quality baseline.

## Boundaries

- The canonical YAML is authoritative; generated glossary/Vale artifacts are
  derived. Do not edit them as sources of truth.
- Validation proves structure, references, and configured rules. It does not
  prove semantic correctness, genuine approval, or that a name is the best
  domain term. Human/domain-expert review remains required.
- Ambiguous terms are intentionally excluded from the Vale accept list so the
  generated ambiguous rules keep them visible.
- The hook is a lifecycle integration, not a substitute for CI/direct CLI
  gates. If it cannot execute, it blocks rather than passing.