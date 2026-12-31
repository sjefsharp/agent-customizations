# Agent customization development

## Repository layout

| Path | Purpose |
| --- | --- |
| `skills/` | Hermes skill packages. A package root contains `SKILL.md`. Use a domain grouping such as `skills/architecture/` where it helps discovery, and use direct children for cross-cutting skills. |
| `hooks/` | Shared Hermes shell hooks and repository policy checks. |
| `tools/` | Repository and deployment utilities, including shared-checkout reconciliation and status reporting. |
| `tests/` | Repository integration and policy tests, including their fixtures. Run them with `python3 -B -m unittest discover -s tests`. |
| `evals/` | Repository-level evaluation scenarios and rubrics. |
| `audit/` | Versioned review evidence tied to an identified revision. |
| `.github/workflows/` | CI for repository checks and skill validation. |
| `.worktrees/` | Git-ignored linked task worktrees created through Hermes. |

Keep a skill's own references, scripts, assets, hooks, tests and evaluations inside its package when they belong to the skill. Resolve package references relative to the skill root. Put skill-local test suites and fixtures under `tests/` within the package. Update their callers when a package path changes. Keep repository-level harnesses outside skill packages and label any use of them explicitly as a repository extension. Keep model assets, credentials, caches and temporary assessment data outside Git.

Use [Agent Skills frontmatter](https://agentskills.io/specification) for every versioned skill. Match `name` to the package directory, use string keys and values in `metadata`, and declare runtime requirements in `compatibility`. Install the pinned dependencies from [the QA skill requirements](skills/skill-quality-assurance/requirements.txt) into the interpreter used for skill validation. The QA skill and creation guard run the official reference validator before publication. CI checks the catalog as well. Keep hook registration and consent in the consuming host. A package may include an optional hook adapter together with the scripts it invokes.

## Checkouts and authoring

- The primary checkout tracks `origin/main` and supplies the shared `skills/` and `hooks/` to consuming Hermes profiles. Use it to inspect and reconcile the default branch. Keep live profile configuration, hook registrations and consent local. See [the README](README.md) for deployment and reporting.
- Begin by identifying the task and inspecting its branch, linked worktree, remote base and pull request. Resume the existing worktree for that task and give independent tasks their own worktrees. For authorized new work, use Hermes to create a named linked worktree under `.worktrees/` from freshly fetched `origin/main`. Verify the starting commit and worktree path before editing.
- Use native Hermes skill management in the task worktree. Before native skill creation, confirm the authoring profile's `skills.create_dir` points at the chosen worktree's `skills/` directory. Edit existing skill files and shared hooks in the linked worktree for the session's task. Resolve any staged Hermes skill request for that worktree before switching or clearing the authoring selection.
- Keep unfinished changes in their own worktree. Git stash and autostash are forbidden. Use native file and patch tools for source edits so the code comment guard can check them. Source changes must contain zero added or changed code comments or docstrings. Preserve existing source comments while editing unrelated lines and put explanations in Markdown.

## Review, merge and maintenance

- Review and validate the task diff, commit the authorized changes and open or update its pull request. Reuse the task's existing pull request. Record the exact head and verification evidence. Open a draft or report a concrete blocker when required evidence is pending.
- Enable squash auto-merge only after the exact head satisfies required checks, independent review, thread disposition and any required human acceptance. Confirm the merge on GitHub and verify that the source branch is gone on the remote. Reconcile the primary checkout by fast-forward from its configured upstream and record the previous revision, target revision and update outcome.
- Before cleaning up branches, compare the live remote heads, local branches, remote-tracking refs, linked worktree status and pull-request state. A remote-tracking ref can outlive its remote branch. After a squash merge, verify the integrated changes against the merge commit and inspect any changes beyond the reviewed PR head. Confirm that associated worktrees are clean and inactive before letting native Hermes maintenance reclaim eligible merged worktrees and local branches. Preserve active worktrees, unintegrated commits and uncommitted changes.
