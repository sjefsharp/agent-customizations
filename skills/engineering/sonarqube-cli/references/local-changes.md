# Analyzing local changes

Source: Analyzing local changes. Verified against `sonar` 1.15.0.

`sonar analyze` is the fastest check on what you are about to commit: it runs every supported analysis on the local change set and returns server-grade results in seconds. With no subcommand it runs local secrets detection plus Sonar Vortex analysis. Secrets work with Cloud, Server, or no connection; Vortex requires a Vortex subscription (Cloud annual Team/Enterprise, or Server 2026.5+ Enterprise/Data Center). To run Vortex only, use `sonar analyze agentic`.

This is **not** a replacement for the SonarScanner CLI in CI/CD: the scanner ingests the whole project and is the source of truth for branch and PR analyses. `sonar analyze` is a fast preview scoped to local changes.

## What the change set contains

- No flags: changes to tracked files, plus untracked, non-ignored files.
- `--staged`: only what `git diff --cached` shows.
- `--file <path>`: specific files inside the project root, repeatable, regardless of Git state. A path outside the root is rejected before analysis starts (exit `2`).
- `--base <ref>`: everything that changed versus the named ref (for example `--base main`).
- In a repository with no commits, the default set is the index (staged) plus untracked, non-ignored files.

`--branch` is available on `agentic` only, not on bare `sonar analyze`; when omitted, the current git branch is auto-detected when on a named branch.

## Depth

| Depth | Behaviour | Default when |
| --- | --- | --- |
| `STANDARD` | Fast, file-focused | exactly one `--file` |
| `DEEP` | Cross-file analysis, multi-file findings | change-set detection, or two or more `--file` paths |

Override with `--depth STANDARD|DEEP`. Per-edit agent hooks use `STANDARD`; completion hooks and end-of-turn instructions use `DEEP`, even for one file. Agent integrations omit `--project`; the CLI assigns each file to the owning project.

```bash
sonar analyze                                     # secrets + agentic, DEEP
sonar analyze --staged
sonar analyze --file src/app.ts                    # STANDARD
sonar analyze --file src/a.ts --file src/b.ts      # DEEP
sonar analyze --base main
sonar analyze --project my-org_my-app
sonar analyze agentic --branch feature/x
sonar analyze agentic --staged
```

## Large change sets

Vortex asks for confirmation when the change set exceeds **50 files**, to prevent runaway scans from branching off the wrong base. In scripts and agents pass `--force` to skip the prompt or `--format json` to suppress prompts entirely.

## Files, project roots, and grouping

Vortex maps each file to a project root using the same discovery as project key auto-detection. For the repo config file written by `sonar link` the root is the entry's `path` relative to the repo root; for `sonar-project.properties` or a connected-mode file it is the directory containing the file; a known mapping uses the recorded directory; an `origin` remote binding means the repo root.

When `--project` is omitted, the directory you run from decides scope, and the deepest project root containing a file wins:

- From a multi-project root, one command analyzes each changed file against its owning project. Text groups findings per project as `<project-key> · N files · N issues`, and progress names the current project (`Project 1/2 · <key>`).
- From inside a project, that project and nested projects under the current directory are in scope; a change-set file owned by a project outside that directory is left out. A `--file` path must sit inside the current directory.

If every Vortex change-set file is excluded, text prints `Vortex analysis: no files to analyze...` and no server call is made; JSON has an empty `files` array and lists exclusions under `ignored`.

Files the connection leaves out are marked `[IGNORED: <reason>]` in text — `binary file`, `file too large`, `outside the repository`, `not in a mapped project`, `project linked to another server or organization` — and appear under a `Not analyzed` header. JSON lists them in `ignored` with `path` and `reason`: `binary`, `oversized`, `outside-repository`, `outside-project`, `other-connection`. On `sonar analyze --format json` that array is `agentic.ignored`; on `agentic` it is top-level `ignored`.

An explicit `--file` that would be left out is an error, exit `2`, with messages such as `File must be inside the project root '<root>': <path>`, `Files must be inside one of the project roots (<roots>):`, or `Files belong to a project linked to another server or organization than the active connection:`.

Passing `--project` pins every file to one key; when it names the discovered project the root is kept, otherwise paths use the repository root (or the current directory outside a Git repo).

Secrets detection still scans the paths you pass and the full change set: change-set findings print relative to the repo root, `--file` findings relative to the current directory, and each path is sent relative to its project root.

## Branch context

The branch name is sent to SonarQube so findings attach to the right branch. `--branch` always wins; auto-detection is skipped on a detached HEAD, when git is unavailable, or outside a repo — pass `--branch` then. Per-edit hooks resolve the branch the same way, so agents need not pass it.

## Exit codes

`0` success with no new issues, `51` analysis succeeded but new issues were reported, `1` analysis failed (server/auth error), `2` invalid flags including a `--file` outside the current directory, outside the projects in scope, or linked to another server/org.

## Output

Text prints secrets results first, then Vortex when subscribed. A clean secrets scan ends with `No secrets found · Nms`; a clean Vortex analysis ends with `No issues found` plus the files-analyzed count.

`sonar analyze --format json` returns one object with:

- `secrets` — `issues[]` (`ruleKey`, `description`, `file`, nested `location` with `startLine`/`startColumn`/`endLine`/`endColumn`, optional `maskedSecret`), `summary`, and optional `warnings` or `error`.
- `agentic` — `files[]` with per-file `issues[]`, `project` when known, `summary`, `analysisDepth` (`STANDARD`/`DEEP`), and `ignored[]` (`path`, `reason`).
- `messages` — informational lines that would appear in text mode.

If the secrets scan fails the JSON stays valid: `secrets.issues` empty, `secrets.summary.totalIssues` `0`, `secrets.error` set, `agentic` null, exit `1`. Detected secrets give exit `51`; a clean secrets scan omits `secrets.error`.

`sonar analyze agentic --format json` still prints JSON for an empty change set: `files`, `ignored`, and `failures` empty, `summary.totalIssues` and `totalFailures` `0`.

```bash
sonar analyze --staged --format json | jq '.agentic.files[].issues[] | select(.severity=="BLOCKER")'
sonar analyze --staged --format json | jq '.secrets.issues[]'
sonar analyze agentic --format json | jq '.analysisDepth'
```

## From an AI agent

After installing an agent integration, the agent can run `sonar analyze` itself. Per-edit analysis runs after each edit for Claude Code, OpenAI Codex, Devin, OpenCode, and Pi; `DEEP` analysis runs when the main agent is about to finish for Claude Code, Codex, Copilot CLI, Grok Build, Devin, OpenCode, and Pi. Antigravity uses end-of-turn instructions instead of hooks. Completion hooks run `DEEP` on the final change set from the working directory the agent reports: Claude Code, Codex, Copilot CLI, OpenCode, and Pi send it in the hook payload; Grok Build uses the first workspace folder; Devin uses `DEVIN_PROJECT_DIR`. Other integrations get instructions to run from a directory containing every changed file, usually the repo root. A per-edit hook stays silent when the file is outside the working directory, no project owns it, or the owning project belongs to another connection.

A directory with no SonarQube configuration stays quiet when you are not logged in, have no git remote, or the remote lookup fails. Several linked projects do not use the missing-project hint. Set the log file to `DEBUG` to see which discovery step found nothing.
