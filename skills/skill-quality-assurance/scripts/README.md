# scripts/ — deterministic Skill Quality Assurance (bundled in `skill-quality-assurance`)

Single checker entry point, controlled policy, boundary fixtures, self-tests, and a narrow
pre_tool_call adapter. This directory is part of the `skill-quality-assurance` package; the
skill owns the semantic audit workflow and rubric. Nothing here is repository-level tooling.

## Layout

- `check.py` — the only checker implementation (stdlib + PyYAML).
- `policy.yaml` — rule IDs, required fields, effective limits, guidance limits, artifact names,
  pattern-set version, revision-binding settings.
- `hook_qa_gate.py` — narrow `pre_tool_call` adapter (allow/block/fail-closed) with `--self-test`.

Audit reports for reviewed corpora live in the repository's `audit/` directory, outside
this skill; they are evidence, not part of the package.

## Usage

```
python3 check.py --skill <dir-or-package> [--root <dir> ...] [--policy policy.yaml] \
                 [--format json|text] [--manifest out.json] \
                 [--expect-revision <sha>] [--edit-manifest map.json]
                 [--self-test] [--strict-major]
```

From the skill root, use `python3 scripts/check.py ...`; from this directory,
`python3 check.py ...`. The default policy resolves to `policy.yaml` next to the checker.

Exit codes: `0` pass (no blockers, no incomplete checks); `1` BLOCKER; `2` incomplete/error
(missing policy, unreadable skill, internal failure, revision mismatch, mandatory check not run);
`3` no blockers but MAJOR/MINOR findings need disposition.

`--self-test` runs the 9 boundary fixtures (100/101 TOC lines, 499/500/501 lines, duplicate key,
name mismatch, broken reference, path escape) and reports per-case expected/actual statuses.

`test_composition.py` proves guard-first composition: guard allow + clean companion = allow;
guard allow + broken companion = block; guard block = block with the companion not consulted;
missing policy and unavailable guard = block fail-closed.

`--expect-revision` takes a full Git object ID. The JSON report includes the content manifest and
digest. `--manifest` can also create a new `.json` file within the current directory or an explicit
`--manifest-root`. Existing files are preserved. `--edit-manifest` reads a `.json` document within
the current working directory. Policy paths resolve within the bundled policy directory unless the
operator supplies an explicit `--policy-root`. Symlinks may resolve only within the corresponding
authorized directory.

## Hook adapter

```
python3 hook_qa_gate.py --self-test
echo '{"hook_event_name":"pre_tool_call","tool_name":"skill_manage","tool_input":{"name":"foo"}}' \
  | python3 hook_qa_gate.py
```

The companion allows repairs in `SQA_AUTHORIZED_ROOTS`, native skill authoring operations such as
`skill_manage` patch and create, and unrelated writes. A direct write to a resolved skill outside
the authorized roots can receive a native block when the current package has a BLOCKER. An `allow`
message is raw hook output. The Hermes dispatcher does not deliver it to the agent. Checker
availability and mandatory verdicts are enforced at publication. The existing worktree guard
continues to apply to its own matched operations.

## Controlled promotion

`promote.py` runs its adjacent bundled checker, validates the candidate against the exact reviewed Git tree and stages only the
verified manifest entries. It revalidates the staged copy, then installs the complete package,
verdict and manifest as a bundle in a sibling release store outside discovery. The bundle identity
includes the revision and hashes of the manifest, checker and policy. A single atomic symlink
replacement activates the bundle. Previous bundles are retained for rollback. An incomplete or
mismatched existing bundle is refused and left in place for inspection. Refusal evidence is stored
separately under `<published>/<name>.refusals/`.

```
python3 promote.py --candidate <skill> --expect-revision <sha> --published <dir> --verdict <file>
```

The checker compares the checked package against the exact Git tree (`git ls-tree`/`git cat-file`),
excluding runtime artifacts (`__pycache__`, `.pytest_cache`, `*.pyc`/`*.pyo`) and comparing symlinks
as link targets, so tracked changes, untracked additions, deletions and renames are refused even when
HEAD is unchanged.

## Read-only execution and dependencies

Python syntax is checked with the built-in `compile()` (no bytecode writes); shell uses `bash -n`.
The checker does not create `__pycache__` inside a package. PyYAML is a required dependency; if it
is unavailable the checker emits a JSON error with exit code 2. The earlier "stdlib-only" claim is
corrected: the checker is Python standard library plus PyYAML.

## Tests

- `test_promotion.py` covers exact content, independent skills, interruption, rollback, concurrent
  publication, policy changes, artifact exclusion and verdict consistency.
- `test_composition.py` exercises synthetic composition with the worktree guard.
- Adapter `--self-test` covers authorized repairs, multi-file edits, new creation, unrelated writes,
  and unavailable feedback.

Isolated checks used Hermes's native runner and discovery function with temporary fixtures. Live
Architect registration, ordering and enforcement are verified in a fresh session during the
controlled Architect deployment. The Solar Mini 4.5 smoke is outside Architect acceptance.

## Trust and promotion

- Every promotion verdict records the checker and policy versions and their SHA-256 digests.
- The reviewed skill bundle at the base revision (including these files) is the trusted
  checker/policy/hook; a candidate cannot modify them without a reviewed PR. CI/hook use
  that base revision; hashes are recorded.
- Promotion re-runs on complete content (including deletions/renames) and stops on any failed,
  unavailable, or mismatched check.
- Local hashes are integrity evidence, not access control; separate controls prevent replacement
  of trusted files or verdicts.
- See the skill reference `references/promotion-and-publication.md` for the write-access matrix and
  the proposed read-only published view.

## Limitations

- Token figures are estimates (`whitespace-estimate v1`), not tokenizer measurements.
- The 500-line, 5,000-token and 100-line TOC rules are advisory for the Architect deployment.
- Security checks are pattern-based within a declared scope, not a substitute for a dedicated
  secret scanner or human review.
- The checker does not execute skill code or validate ArchiMate semantics.
