# Validation Boundaries

This reference defines what validation can and cannot establish. It applies to
vocabulary, terminology documentation, and naming checks.

## 1. Categories

### 1.1 Deterministically enforceable

These can be checked by a program with a defined input and expected result:

- required fields present and non-empty;
- types and allowed enum values;
- stable concept ID uniqueness;
- valid context names or `Cross-context`;
- referential integrity for `deprecated_by`, `related`, and mappings;
- placeholder/TODO detection;
- duplicate term/ID/alias cases within a scope;
- configured naming patterns (generic tokens, reserved procedural verbs,
  convention violations when a language convention is configured);
- file/link existence and basic document structure.

A deterministic check has a pass/fail result, a scope, and a diagnostic. It may
still depend on the correctness of its rules and data; it proves the rule was
applied, not that the rule is semantically right.

### 1.2 Detectable terminology inconsistencies

These can be flagged with a location and confidence, but may have false
positives/negatives:

- unapproved synonyms or variants used in prose;
- an ambiguous term used without qualification;
- case/variant differences that the policy treats as errors;
- deprecated terms in active documents;
- a term used outside its declared context;
- inconsistent spelling of a preferred term.

Detection is not proof. A flag may be legitimate (technical term, quoted name,
code identifier, mathematical notation) or may miss a real inconsistency. Use
allowlists, scopes, and review; report false positives/negatives.

### 1.3 Context-dependent semantic judgments

These require domain or human judgment:

- whether a definition is accurate, complete, and non-circular in context;
- whether a term is appropriately scoped or should be split/merged;
- whether a name is meaningful for the domain and its users;
- whether a bounded context or boundary is correct;
- whether an example is representative;
- whether an approval was genuine and sufficient.

A clean validation report does not establish these. Do not claim deterministic
proof of arbitrary semantic correctness.

### 1.4 Human approval requirements

Authoritative definitions, changes to approved terminology, and business-meaning
decisions require explicit approval. Record who approved, what was approved,
and when. Provisional entries remain provisional until approved. Do not use a
validator as a substitute for approval.

## 2. False positives and false negatives

Report both explicitly.

- **False positive:** a valid term/identifier flagged. Common causes: overbroad
  regex, technical identifiers, quoted names, generated code, mathematical
  notation, framework-required names, legitimate context differences.
- **False negative:** a real violation not flagged. Common causes: scope limits,
  language/parser limitations, dynamic names, indirect references, synonyms not
  in the rule, or semantic issues outside deterministic checks.

Mitigations: narrow scopes, allowlists, justified exceptions, multiple
validators, review, and fixture coverage. Do not weaken a check to eliminate a
false positive without recording the trade-off.

## 3. Hooks, CLI, and CI

- Hooks are lifecycle integrations. They can validate changed artifacts and
  return diagnostics, but they may be advisory, may not see every operation, and
  cannot reliably block all paths. A hook failure is not automatically a
  validation failure, and a validation pass is not a hook execution.
- A hook that cannot reliably block an operation should not be described as
  enforcement. Use direct CLI/CI validation for the gate, and document the
  limitation.
- Reuse the same validators for direct CLI execution and CI where practical so
  results are consistent. Record the command, input, exit status, and output.
- Mandatory validation must not silently report success when it did not execute.
  Distinguish PASS, FAIL, SKIP/UNVERIFIED/BLOCKED, and hook errors. Skipped or
  unavailable checks are not passes.
- Prevent recursive hook execution and loops. Keep hooks lightweight; avoid
  invoking the agent or recursive tools from a hook.
- Do not let a hook modify authoritative data or bypass approval. It can report
  and, where explicitly designed, suggest corrections; it should not silently
  rewrite definitions.

## 4. Reporting

A validation report should state:

- validator/tool version and command;
- input files/scope and canonical source;
- rule set/version and any generated configuration;
- per-check results (PASS/FAIL/SKIP/BLOCKED) and counts;
- diagnostics with location and actionable guidance;
- false positives/negatives and known limitations;
- semantic review status and approval status separately;
- whether the result is deterministic, detectable, or judgmental.

Do not collapse these into a single "valid" claim without qualification.

## 5. Known validation limits

- Approval is syntactic. Requiring `approved_by`, `provenance`, and `approved_at` proves a field is present; it does not prove the approval is genuine, dated, or that an authority actually reviewed the term. A vocabulary can be 100% `provisional` and still exit PASS. Human/domain-expert approval remains separate from tooling.
- Context-specificity is detected, not enforced. The same term with different definitions in different contexts is valid and produces a warning (`CROSS_CONTEXT_DIFFERENCE`), not an error. Cross-context `context_map` entries are optional; their absence does not fail validation.
- Ambiguity is token-based. Generated Vale rules warn on any capitalized occurrence of an ambiguous term, including qualified uses (e.g. `"billing Mode"`), and cannot recognize that a term has been qualified. Lowercase occurrences (`"billing mode"`) are not flagged by case-sensitive `Vale.Terms`.
- Deprecated terms that contain an accepted term (e.g. `"Legacy Invoice"` contains `"Invoice"`) can pass Vale silently because the accept list shadows the reject list. Deprecated terms and their aliases are written to `reject.txt`, but phrase overlap remains a Vale limitation.
- Naming is heuristic. The validator uses fixed token lists, so `processData` is flagged although it may be meaningful in a data-processing domain, while `processRecords` may pass. Single-letter identifiers outside the allowed loop/math set are flagged by default; use `--allow-single-letters` to opt out. Generated/vendored files under `node_modules`, `vendor`, `generated`, `dist`, `build`, `target`, `gen`, `third_party`, `__pycache__`, `.git`, `.venv`, `venv`, and files named `autogenerated.py`, `*_generated.py`, or `generated_client.py` are ignored by default.
- Language coverage is uneven. Python uses AST parsing; JavaScript/TypeScript/Java/Go/Rust/C#/PHP/Ruby/C/C++/Kotlin/Swift and `.mjs/.cjs/.mts/.cts` use conservative lexical scans that can miss dynamic or indirect names and can double-count comments/string contents. Unsupported extensions are silently skipped unless reported as `unsupported_extensions`.
- The hook is a lifecycle integration, not a substitute for CI or direct CLI gates. It blocks on validator failure or execution failure and fails closed when validators/schema/CUE are missing or DEGRADED, but it is not a semantic proof and does not replace human review.