# Promotion, publication and trusted versions

This reference defines the controlled publication step for `skill-quality-assurance`
and the skills it gates. It is policy documentation; the executable checks live in
`scripts/check.py` and the adapter in `scripts/hook_qa_gate.py` inside this skill.

## Controlled publication step

1. **Identify the exact reviewed commit.** Record the commit, tree/content manifest hash,
   and the diff/commit identity. A promotion is bound to that content, not to a branch tip.
2. **Select trusted tool versions.** Checker version and policy version are pinned in the
   reviewed skill bundle under `scripts/`; the candidate cannot modify them without a
   reviewed PR.
3. **Re-run on the complete content.** Run the checker over the full candidate, including
   changed, deleted and renamed files. Use `--expect-revision` and `--manifest`; a missing,
   failed, unavailable or different-revision run stops publication.
4. **Verify the verdict binding.** The stored verdict must contain the same commit, manifest
   hash, checker version, policy version and schema version as the publication step.
5. **Publish through the controlled step.** Only then update the published view. A mandatory
   check that fails, is unavailable, or covers a different revision must stop publication.

Stop conditions (any one blocks):

- BLOCKER finding, or any mandatory rule not run (exit 2).
- Revision mismatch between reviewed commit and checked content.
- Checker/policy version missing, changed, or not the trusted version.
- Complete-content check skipped, partial, or unable to include deletions/renames.
- Trusted files replaced or unreadable; hash mismatch for protected files.
- Self-test suite failing (SQ-R08) when required.

## Trusted files and write access

| Artifact | Trusted location (proposed) | Who may write | Control |
|---|---|---|---|
| Checker `check.py` | `scripts/check.py` in the reviewed base revision of this skill bundle; hash recorded | Maintainers via reviewed PR | Reviewed bundle + protected base revision used by CI/hook; hash recorded |
| Policy `policy.yaml` | `scripts/policy.yaml` in the reviewed bundle, versioned | Maintainers via reviewed PR | Policy version bound in every verdict |
| Hook adapter | `scripts/hook_qa_gate.py` + profile registration | Maintainers via reviewed PR; registration changes need approval | Allowlist/approval records; registration verified in a fresh session |
| Published view | read-only checkout/archive of an approved tag or release | Controlled publication step only | Read-only permissions; no agent write path |
| Verdict artifact | controlled store/object storage | Publication step | Bound to commit/manifest/tool versions; tamper-evident record |

Local hashes are evidence of integrity, not proof of access control. Separate controls
must prevent the candidate or agent process from replacing the trusted checker, policy,
hook, or verdict. In this repository those controls are: the worktree guard (no writes to
`main`/published view from agents), reviewed PRs, the reviewed skill bundle at the base
revision (including `scripts/`), and (proposed) a required check plus read-only published view.

## Read-only published view (simplest verified option)

Proposed: a separate read-only checkout (or archive) of the approved tag, exposed through
the profile's external skill discovery. Agents read from it; they do not write it. The
worktree remains the authoring surface; promotion updates the published view only through
the controlled step.

A tag is used only if it provides an identified operational benefit (for example, a stable
immutable reference for rollback or for multiple profiles). Otherwise the approved commit
plus manifest hash is sufficient. The proposal must state the benefit before using a tag.

## Approval record for the initial trusted checker/policy

Record: checker version, policy version, schema version, commit reviewed, self-test result,
audit findings and dispositions, approver, date, and the exact command/exit code. Later policy
changes follow the same reviewed promotion path with a new policy version and a fresh verdict
bound to that version.

## What this reference does not claim

It does not claim that local hashes prevent a malicious local process; that requires the
access-control controls above and, where available, OS/permission or server-side enforcement.
It does not replace human review for semantic or domain decisions.