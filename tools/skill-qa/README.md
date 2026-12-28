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