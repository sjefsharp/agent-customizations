# Naming Rules and Deterministic Detection

This reference defines meaningful naming policy and the limits of deterministic
detection. It complements the `ubiquitous-language` skill.

## 1. Policy

Prefer names that state the domain concept or behavior and are understandable
to the people who maintain the artifact.

Meaningful examples:

- `assessStakeholderConcern`
- `registerArchitecturePrinciple`
- `validateArchitectureHandoff`
- `identifyBusinessCapability`

Meaningless or weak examples where deterministically detectable:

- `task1`, `task2`, `function1`, `process1`
- `processSomething`, `doStuff`, `handleData`
- `data123`, `value1`, `temp1`, `result2`
- `foo`, `bar`, `baz` as production identifiers (not in tests/examples)

Respect:

- programming-language and framework conventions (for example, language
  casing, required exports, framework hooks/names);
- established technical terminology and public API names;
- mathematical notation and short conventional loop indices (`i`, `j`) in
  bounded scope;
- generated code, vendored code, and third-party code;
- justified exceptions, recorded with a reason.

Do not require every technical identifier to appear in the business glossary.
Do not automatically rename existing code. A rename is a change set with
semantic, compatibility, reference, and test considerations. Prefer a proposal
with evidence and a review; do not mass-rename.

## 2. Scope and language awareness

- Scope: production source files by default; tests, docs, and generated/vendored
  code can be included or excluded by explicit configuration.
- Python: use the AST to inspect functions, classes, methods, arguments, and
  assignments. This is more reliable than regex for names, decorators, and
  scoping.
- JavaScript/TypeScript and other languages: use conservative lexical scanning
  with explicit limitations, or an existing language toolchain/linter when one
  is configured. Do not claim AST-level precision that was not used.
- Documentation: check prose terminology with the vocabulary/Vale rules, not
  code identifiers.
- Generated/vendored code: skip by default or use an explicit exception; do not
  rename generated outputs.

## 3. Deterministic detection design

A small, scoped validator can detect:

- numbered generic nouns: `task\d+`, `data\d+`, `function\d+`, `process\d+`,
  `step\d+`, `item\d+` in non-test production contexts, subject to policy;
- placeholder/generic words: `doStuff`, `processSomething`, `handleData`,
  `manageStuff`, `foo`, `bar`, `baz` (outside tests/examples);
- reserved procedural verbs combined with generic objects in domain contexts,
  if the project policy enables it;
- obvious convention violations for a configured language/context (for example,
  Python snake_case for functions/variables, CamelCase for classes), with
  framework exceptions;
- identifiers that are only a number or a single non-conventional character,
  except allowed mathematical/loop contexts.

It should not attempt to prove that every name is meaningful, that a name is
the best domain term, or that a rename is safe. Those require review.

Implementation notes:

- Use Python's `ast` for Python; use a declarative rule table for patterns.
- Support an exceptions file or inline markers for justified cases; each
  exception records a reason and owner where practical.
- Report file, line, identifier, rule, and a concrete suggestion.
- Fail closed on parse errors for Python; for regex-based languages, report
  unsupported/scanned-with-limitations rather than silently passing.
- Keep the rule set small, tested, and configurable; avoid noise on legitimate
  identifiers.
- Distinguish "detected" from "approved": a finding is a review prompt, not a
  semantic judgment, unless the project policy makes the rule blocking.

## 4. What is not detected

- Indirect/dynamic names, strings used as identifiers, metaprogramming, and
  generated names not visible statically.
- Semantic quality of a non-generic name (`processData` may be meaningful in a
  data-processing domain; `data1` is not).
- Whether a rename breaks behavior, compatibility, or external contracts.
- Domain appropriateness without context and expertise.

## 5. Examples

| Identifier | Policy outcome | Reason |
|---|---|---|
| `assessStakeholderConcern` | Accept | Domain-oriented verb+noun |
| `registerArchitecturePrinciple` | Accept | Domain-oriented |
| `validateArchitectureHandoff` | Accept | Domain-oriented |
| `identifyBusinessCapability` | Accept | Domain-oriented |
| `task1`, `task2` | Flag | Numbered generic placeholder |
| `function1`, `process1` | Flag | Numbered generic placeholder |
| `data123` | Flag | Numbered generic placeholder |
| `processSomething`, `doStuff` | Flag | Generic/ambiguous verb |
| `getHTTP` | Accept (configurable) | Established technical term/acronym; policy may require `fetchHttp` |
| `id`, `x`, `i` | Accept in allowed context | Conventional identifier/mathematical/loop notation |
| `render` | Accept if framework-required | Framework/convention exception |
| `UserRepository` | Accept (configurable) | Established technical pattern; not necessarily business glossary |

The examples illustrate policy and are not a mandatory project vocabulary.

## 6. Operational notes

- Single-letter identifiers outside the allowed loop/math set (`i`, `j`, `x`, `y`, `n`) are flagged by default. Use `--allow-single-letters` to opt out; mathematical and loop notation is expected to use the allowed set.
- `--conventions` checks Python functions, classes, and arguments against `snake_case`/PascalCase. It is language-specific and will flag the camelCase examples above in a Python project; that is a convention choice, not a semantic defect. It does not check variables, JS/TS, or other languages.
- Generated/vendored directories (`node_modules`, `vendor`, `generated`, `dist`, `build`, `target`, `gen`, `third_party`, `__pycache__`, `.git`, `.venv`, `venv`) and generated file names (`autogenerated.py`, `*_generated.py`, `generated_client.py`) are ignored by default. Use `include_tests` to include test/spec files.
- Exceptions are configured with `allow` entries (`symbol` or `pattern`) plus `ignore_paths`. Reason/owner/date are documented but not enforced by the tool; exceptions are global, not file/line/rule-scoped, and unused exceptions are not reported. The hook honors a project `naming-exceptions.yaml`/`naming-exceptions.yml` when present.
- The hook blocks on validator failure/execution failure and fails closed when validators/schema/CUE are missing or DEGRADED; it does not replace CI or direct CLI gates and is not a semantic proof.