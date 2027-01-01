---
name: pr-review-remediation
description: "Resolve PR review comments and static-analysis findings."
license: MIT
compatibility: "Verified on Linux. Uses git/gh and the SonarQube CLI where applicable."
metadata:
  version: "1.0.0"
  author: "Hermes Agent"
  platforms:
    - Linux
  hermes:
    tags: "pull-request, review, remediation, static-analysis, verification"
---

# `pr-review-remediation` — PR Review & CI Cleanup

`pr-review-remediation` is the procedure for resolving PR review comments and static-analysis findings, verifying the result, and updating the PR. It owns the remediation loop; it does not merge, approve, or publish without explicit approval. Use `pr-risk-artifact` for the PR Body and HTML risk report after the final push.

## Table of Contents

- [When to Use](#when-to-use)
- [Do not activate](#do-not-activate)
- [Workflow](#workflow)
- [Pitfalls](#pitfalls)
- [Verification](#verification)
- [Non-goals](#non-goals)

## When to Use

Use this skill when:

- A PR has review comments (inline threads or reviews) that need code, docs, or config changes or a reasoned response.
- Static analysis (for example, SonarQube) reports issues on a branch or pull request.
- The task is to fix, verify, resolve threads, update CI, and bring the PR to a clean, merge-ready state.
- You need to decide whether a finding is a real defect, a false positive, or an accepted risk, and record the basis.

Do not use it for pure PR reporting or artifact generation (use `pr-risk-artifact`), architecture modeling, or general GitHub operations with no remediation.

## Workflow

1. **Scope and inspect.** Read the PR diff, all inline comments and reviews, CI/static-analysis findings, and repository instructions and hook rules. Treat "fix these items" as the scope; do not ask which items to fix. If a genuinely ambiguous choice remains, ask one consolidated question with options, not one per item.
2. **Use a linked worktree from the latest base.** Keep the primary checkout clean. Follow the repository's commit/push/PR hooks: commit and push as standalone commands with an explicit workdir; open or update a PR with the correct base/head, no draft, a clean diff, and the pushed head; do not merge, approve, or publish without explicit approval.
3. **Triage each item.** Classify it as a real defect, docs/config fix, false positive, or accepted risk. State the evidence and the fix or response. Fix what the user asked; do not widen scope into unrelated refactors.
4. **Fix and update every consumer.** When you change a validator version, case count, CLI output, or documented behavior, update CI assertions, repository tests, docs/examples, and golden fixtures in the same change. Grep for the old symbol/version/count before editing; hand-rolled mocks and tests can reimplement the old shape and fail on a shard you did not run.
5. **Verify with the CI interpreter and commands.** Run the relevant full test file/self-tests, lint/YAML, and static analysis. Use the project/runtime environment; a bare `python3` missing a dependency is an environment issue, not a code failure. Re-run twice when reproducibility is claimed. Record exit codes and exact commands.
6. **Resolve review threads only after the fix/response and verification.** Use the review-thread API to resolve each thread and reply or summarize the resolution. If you disagree, explain the evidence and ask for a decision once; do not loop.
7. **Triage static analysis.** List issues for the PR/branch, inspect the rule/component/line/flow, and fix real defects. For a genuine false positive, use the SonarQube API transition to false-positive with a specific justification (for example, a local CLI input rather than HTTP, parsed as JSON and not executed, not used in a shell/URL/SQL sink, with a path check), then re-list and confirm zero open issues. Do not blanket-suppress or hide real vulnerabilities; a disposition must be justified and reversible.
8. **Update the PR.** Commit/push, rerun CI, and confirm all required checks pass and the merge state is clean/ready. If `pr-risk-artifact` is in play, regenerate and test the PR body/artifact bound to the new head and dry-run the publish; publish only with explicit approval.
9. **Report concisely.** State what changed, verification commands/results, remaining risks/unknowns, and the PR state/URL. Do not ask the user to repeat the request or re-explain what they already said.

## Pitfalls

- **Grep the test tree for the SYMBOL/version/count before widening a helper or bumping a contract.** Hand-rolled mocks and tests reimplement the old shape and fail on a shard you did not run.
- **Use the CI interpreter/dependency environment for self-tests.** A bare `python3` missing a module is an environment issue; activate the project/runtime environment or install only with approval. Do not turn a local PATH failure into a code failure.
- **Resolve a thread only after a fix/response and a verification command.** Otherwise you have closed a review without evidence.
- **Classify every static-analysis issue.** Real defect, false positive, or accepted risk; a false positive needs a specific mechanism/justification, not a blanket suppression. Keep dispositions reversible.
- **Regenerate the PR report after every push.** A report bound to an old head is stale, not a pass. Use `pr-risk-artifact` and test freshness.
- **Do not merge, approve, or publish without explicit approval.** This skill reports risk and evidence; it does not decide merge readiness.

## Verification

- Run the relevant full test suite/self-tests, lint/YAML, and static analysis; capture exit codes and exact commands.
- Re-run deterministically when the task requires reproducibility; one green run is not reproducibility.
- Confirm every review thread is resolved or explicitly answered, every required CI check is green, and the PR merge state is clean/ready.
- If `pr-risk-artifact` is used: rebuild/test the body/artifact at the new head, dry-run publish, and confirm the freshness banner is fresh.

## Non-goals

This skill does not merge PRs, approve reviews, fix production architecture models, replace CI, or guarantee that a low risk score means safe. It does not interpret ArchiMate or other domain semantics. It does not publish without explicit approval and does not use network access in core deterministic paths.
