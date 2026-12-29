# Agent Customizations

`skills/` contains the skills loaded by Hermes. `hooks/` contains the shared tool and repository guards. `tests/` verifies the guards and release activation, and `skills/skill-quality-assurance/scripts/validate_skill_md.py` owns structural skill quality checks S01–S09: frontmatter/name/description, line/token limits, table of contents, package-relative references and documented commands, its 28-case self-test, script/function naming, script/command integrity, reference depth/link completeness, and optional evaluation metadata. Run `python3 -B -m unittest discover -s tests`; CI adds clean-room, determinism, JSON/self-audit, and pre-existing non-gating reports. [AGENTS.md](AGENTS.md) defines the Git and review workflow.

## Authoring

Use the task's existing linked worktree, branch and pull request. For new work, start one worktree from synchronized `main`. Set `skills.create_dir` for the authoring profile to that worktree's `skills/` directory with `hermes config set`. The repository hook rejects skill mutations that resolve to any other skill directory. The authoring profile sees the selected working copies first. Other profiles continue to load the approved release.

Write hook changes under the same worktree's `hooks/` directory. Run the tests and open or update the task's pull request. Record the change, rationale, verification and exact head in the PR. Use squash auto-merge after successful checks and review.

## Use an approved revision

The working checkout and the shared runtime release have different paths. Configure all consuming Hermes profiles to load `<release-root>/current/skills` through `skills.external_dirs` and register shell hooks that point to `<release-root>/current/hooks`. The skill-quality-assurance skill contains its validator at `<release-root>/current/skills/skill-quality-assurance/scripts/validate_skill_md.py`. Use the native Hermes runner and profile approvals. Keep the live profile settings, credentials and approvals outside Git.

After confirming the merge and fast-forwarding the primary checkout, activate the exact merged commit:

```sh
python3 tools/activate-release.py --repository <checkout> --release-root <release-root> --revision <merge-sha>
```

Activation checks that the revision is in the fetched protected branch history. It prepares the Git snapshot outside discovery, makes the release files read-only, then swaps a single symlink to expose skills and hooks together. Keep release activation with the operator who verifies the merge and the active hook approvals. Approve the reviewed hook commands per profile and run `hermes hooks doctor` in a fresh launch. To roll back, run the same activation command with the previous approved SHA and verify its approvals. The current version can be inspected with `readlink <release-root>/current`.

The existing repository maintenance task removes clean merged worktrees and local branches and fast-forwards `main`. Close the authoring session and clear its temporary `skills.create_dir` selection when the task is done. A selection pointing to a removed worktree cannot authorize skill writes.
