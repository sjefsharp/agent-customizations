# tools/skill-qa — deterministic Skill Quality Assurance

Single checker entry point, controlled policy, boundary fixtures, self-tests, and a narrow
pre_tool_call adapter. This is a supporting component of the `skill-quality-assurance` skill;
the skill owns the semantic audit workflow and rubric.

## Layout

- `check.py` — the only checker implementation (stdlib + PyYAML).
- `policy.yaml` — rule IDs, required fields, effective limits, guidance limits, artifact names,
  pattern-set version, revision-binding settings.
- `hook_qa_gate.py` — narrow `pre_tool_call` adapter (allow/block/fail-closed) with `--self-test`.
- `../audit/` — audit reports for reviewed corpora.

## Usage

```
python3 check.py --skill <dir-or-package> [--root <dir> ...] [--policy policy.yaml]
                 [--format json|text] [--manifest out.json]
                 [--expect-revision <sha>] [--edit-manifest map.json]
                 [--self-test] [--strict-major]
```

Exit codes: `0` pass (no blockers, no incomplete checks); `1` BLOCKER; `2` incomplete/error
(missing policy, unreadable skill, internal failure, revision mismatch, mandatory check not run);
`3` no blockers but MAJOR/MINOR findings need disposition.

`--self-test` runs the 9 boundary fixtures (100/101 TOC lines, 499/500/501 lines, duplicate key,
name mismatch, broken reference, path escape) and reports per-case expected/actual statuses.

`test_composition.py` proves guard-first composition: guard allow + clean companion = allow;
guard allow + broken companion = block; guard block = block with the companion not consulted;
missing policy and unavailable guard = block fail-closed.

`--expect-revision` binds the verdict to a reviewed commit; `--manifest` writes the content
manifest (sorted path → SHA-256) and its digest. A promotion must use both plus the trusted
checker/policy versions and must re-run on the complete content. A skill outside a git
repository with `--expect-revision` is BLOCKER (exit 1), never a pass.

## Hook adapter

```
python3 hook_qa_gate.py --self-test
echo '{"hook_event_name":"pre_tool_call","tool_name":"skill_manage","tool_input":{"name":"foo"}}' \
  | python3 hook_qa_gate.py
```

It blocks on BLOCKER (exit 1) and on incomplete/error (exit 2), allows clean/exit-3 candidates with
disposition feedback, and fails closed on missing checker/policy, malformed JSON, or timeout.
It does not block on MAJOR/MINOR at pre_tool; those are disposition items at promotion.
Terminal/execute_code are not reliably decidable and are allowed only with a coverage note; use the
worktree guard and promotion check for those.

## Controlled promotion (v2, transactional)

`promote.py` preflights the verdict/archive destinations, validates the candidate against the exact
reviewed Git tree, stages only the verified manifest entries (no `__pycache__`, modes and symlinks
preserved), revalidates the staged copy and its manifest, then activates content and verdict through
one boundary with rollback. It writes the active verdict only after the package is in place, stores
refusal evidence separately under `<published>/<name>.refusals/`, and keeps previous versions in an
archive outside the discovery root (default: a sibling `<published>.archive`). A normal A-to-B update
succeeds on the first attempt; an inconsistent active package/verdict, an unavailable verdict
destination, or an interrupted activation leaves the previous content and its successful verdict
intact and consistent.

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

- `test_promotion.py`: clean promotion, normal A-to-B update, tracked change with unchanged HEAD,
  untracked addition, deletion, rename, stale/inconsistent verdict, unavailable verdict destination,
  interrupted activation with rollback, retry, concurrent offers, verified file set (no `__pycache__`,
  modes, symlinks), incomplete/missing checker results, and the A-to-B-to-A rehearsal (52 checks).
- `test_composition.py`: guard-first composition with feedback-only content (5 checks).
- Adapter `--self-test`: 13 checks including repairs, multi-file edits, new-create, unrelated writes,
  and feedback-unavailable cases.

Native end-to-end dispatch through a Hermes runtime was not run: `hermes hooks test` only fires hooks
declared in the active profile config, and a minimal temporary `HERMES_HOME` bootstraps
`hermes-agent[all]` (uv/uvloop) which fails offline or under the disk quota, with no CLI flag to run
an arbitrary hook command with a payload. Registration, ordering and enforcement therefore remain
open pending a fresh-session native test after Gate 2.

## Trust and promotion

- The checker and policy are pinned by version and bound into every verdict.
- The candidate must not modify the trusted checker/policy/hook; CI/hook use the base-revision or
  protected copy.
- Promotion re-runs on complete content (including deletions/renames) and stops on any failed,
  unavailable, or mismatched check.
- Local hashes are integrity evidence, not access control; separate controls prevent replacement
  of trusted files or verdicts.
- See the skill reference `references/promotion-and-publication.md` for the write-access matrix and
  the proposed read-only published view.

## Limitations

- Token figures are estimates (`whitespace-estimate v1`), not tokenizer measurements.
- The 500-line, 5,000-token and 100-line TOC rules are advisory for the first pilot.
- Security checks are pattern-based within a declared scope, not a substitute for a dedicated
  secret scanner or human review.
- The checker does not execute skill code or validate ArchiMate semantics.