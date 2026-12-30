# Agent Customizations

`skills/` contains the skills loaded by Hermes. `hooks/` contains the shared tool and repository guards. `tests/` verifies the guards and release activation, and `skills/skill-quality-assurance/scripts/validate_skill_md.py` owns structural skill quality checks S01–S09: frontmatter/name/description, line/token limits, table of contents, package-relative references and documented commands, its 28-case self-test, script/function naming, script/command integrity, reference depth/link completeness, and optional evaluation metadata. Run `python3 -B -m unittest discover -s tests`; CI adds clean-room, determinism, JSON/self-audit, and pre-existing non-gating reports. [AGENTS.md](AGENTS.md) defines the Git and review workflow.

## Authoring

Use the task's existing linked worktree, branch and pull request. For new work, fetch the remote and start one worktree from `origin/main`. Set `skills.create_dir` for the authoring profile to that worktree's `skills/` directory with `hermes config set`. The repository hook rejects skill mutations that resolve to any other skill directory. The authoring profile sees the selected working copies first. Other profiles load the primary checkout. Resolve any matching staged skill change before switching or clearing the worktree selection.

Write hook changes under the same worktree's `hooks/` directory. Run the tests and open or update the task's pull request. Record the change, rationale, verification and exact head in the PR. Use squash auto-merge after successful checks and review.

## Hermes hook policy

Register the guards as [Hermes shell hooks](https://hermesagent.com/docs/user-guide/features/hooks#shell-hooks). Give the comment and repository guards a user-managed Python interpreter with Pygments and PyYAML. Pass the profile home, repository path and expected origin in the repository guard command as before. Both guards use the documented hook JSON on stdin and have no Hermes Python imports.

- Use a fail-closed `pre_tool_call` registration for the repository guard on terminal, code execution, skill management, and file-write calls. It permits `skill_manage` only in the authoring profile and validates new drafts against the selected worktree. Use `skill_manage` for creation only, then use full-file writes or exact replacements within the selected worktree for subsequent edits and supporting files. Add `skills.write_approval: true` for the profile so Hermes stages skill creation for operator review.
- Run the repository guard on `post_tool_call` with the `^skill_manage$` matcher to audit successfully created packages. The hook skips staged requests. The `pre_verify` check audits newly added skill packages in the turn's changed paths, and the required pull-request workflow validates every newly added skill package in the diff, including creations applied through `/skills approve`.
- Use a fail-closed `pre_tool_call` registration for the comment guard on file edits and Git commit or push commands. The guard checks full-file writes and exact replacements with Pygments. Use absolute paths for file edits and an explicit absolute terminal `workdir` for Git writes so the hook and tool act on the same worktree. If a patch depends on fuzzy matching or arrives as an opaque patch body, re-read the file and provide an exact replacement or a full-file write. Git staging and pull-request checks also inspect the resulting source diff.
- Use Hermes [terminal deny rules](https://hermesagent.com/docs/user-guide/security#user-defined-deny-rules-approvalsdeny) for stash and autostash, while the repository guard also checks tool arguments that may carry a Git command. Retain the pull-request merge check as a fail-closed shell hook for exact-head checks and thread disposition. GitHub enforces the configured protected-branch requirements.

## Use the primary checkout

For direct loading, configure each Hermes profile's `skills.external_dirs` with the primary checkout's `skills/` directory and register the shared shell hooks from its `hooks/` directory. Keep the primary checkout on the remote default branch and use linked worktrees for changes. Verify the loaded skill paths in fresh sessions, approve the new hook commands per profile and run `hermes hooks doctor`. Keep live profile settings, credentials and approvals outside Git. Repository instructions belong in `AGENTS.md` and load in the project worktree.

Hook consent is scoped to the event and command. A file update at the same path can change what an installed hook executes without a fresh consent prompt. Review those changes on the PR before merge. The snapshot utility in `tools/activate-release.py` remains available for profiles that use the previous release directory.

## Periodic update and delivery

Use one Hermes script-only job for the primary checkout. Its script wrapper runs this command with an absolute checkout path. The updater writes `shared/agent-customizations-checkout.json` in the installation's Hermes home.

```sh
python3 -B "$checkout/tools/reconcile-default.py" --repository "$checkout"
```

The updater validates `origin` against this repository, reads the GitHub default branch and corresponding SHA, checks the local branch and worktree, and takes a repository lock. It advances the primary checkout only by fast-forward to the fetched SHA and confirms the result. A local change, a different branch, divergent history or a remote failure records a blocked status. The job preserves a successful update event through subsequent unchanged runs.

Each consuming profile uses a read-only wrapper under its own Hermes `scripts/` directory:

```sh
python3 -B "$checkout/tools/report-checkout.py"
```

Use the wrapper as both `monitor_script` and `script` in a Hermes notification job. The monitor suppresses repeated output and the pre-run script skips the agent when there is no report. Use `deliver: inbox,all` for the inbox and configured home channels of that profile. Set `enabled_toolsets: []` on these jobs. Ask the delivery agent to forward the report verbatim. Check the execution and delivery outcomes separately. [Hermes scheduled tasks](https://hermesagent.com/docs/user-guide/features/cron)

Use [Hermes worktree maintenance](https://hermesagent.com/docs/user-guide/git-worktrees) to inspect and reclaim eligible worktrees. Close the authoring session and clear its temporary `skills.create_dir` selection when the task is done. A selection pointing to a removed worktree cannot authorize skill writes.
