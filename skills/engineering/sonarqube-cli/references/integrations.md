# Integrations: AI agents and Git

Source: Overview, Git hooks, Quickstart. Verified against `sonar` 1.15.0.

Every `sonar integrate` installs **globally** on this machine, applying to every project: secrets-detection hooks, the SonarQube MCP server where applicable, and Vortex analysis/context features when the connection has a Vortex subscription. The exception is `sonar integrate git --local`, which installs the Git hook for the current repository only. There is no project-scoped mode for agent integrations, and `sonar integrate` does not accept `--project`/`-p` (that flag stays valid on `sonar analyze`, `sonar list issues`, etc.). `-g/--global` is still accepted on each agent subcommand for compatibility but is deprecated since 1.9.0 and prints a warning telling you to omit it; the install is already global. On `sonar integrate git`, `--global` and `--local` cannot be combined.

## Usage

```bash
sonar integrate                                  # interactive picker of detected agents and existing integrations
sonar integrate claude                           # or copilot, codex, antigravity, grok-build, opencode, devin, pi
sonar integrate claude --non-interactive
sonar integrate git                              # pre-commit by default
sonar integrate git --hook pre-push --non-interactive
sonar integrate git --local                       # this repo only (Husky or a pre-commit framework)
```

Bare `sonar integrate` lists agents detected on the machine and tools already integrated. It does not install every detected agent in bulk. When Claude Code is detected together with Grok Build, Copilot, or Devin, it prints one note naming each detected pair and stating they may conflict at the hook level.

Agent detection checks the tool's configuration and, for supported agents, its executable on `PATH`. If it cannot detect the agent it prints `<Agent> was not detected on this machine. The integration will still be installed.` and continues — the warning is informational.

## Agents and install locations

| Agent | Command | Where files land |
| --- | --- | --- |
| Claude Code | `sonar integrate claude` | Its config directory (override with `$CLAUDE_CONFIG_DIR`) |
| GitHub Copilot CLI | `sonar integrate copilot` | Its config directory (override with `$COPILOT_HOME`) |
| OpenAI Codex | `sonar integrate codex` | Its config directory (override with `$CODEX_HOME`) |
| Grok Build | `sonar integrate grok-build` | Its Cursor-style config directory |
| Devin | `sonar integrate devin` | Its config directory (platform default), holding its JSON config files |
| Google Antigravity | `sonar integrate antigravity` | Its config directory for hooks and MCP; prompt-secrets and Vortex snippets in its GEMINI.md |
| OpenCode | `sonar integrate opencode` | Its config directory (override with `$OPENCODE_CONFIG_DIR`); `$OPENCODE_CONFIG` can select another MCP file |
| Pi | `sonar integrate pi` | Its agent directory (override with `$PI_CODING_AGENT_DIR`); extensions and mcp.json there |
| Git | `sonar integrate git` | The CLI's global hooks directory (sets `git config --global core.hooksPath`); with `--local`, the current repo (a plain hooks directory, Husky, or a pre-commit framework) |

Shared auxiliary binaries live in the CLI's per-user bin directory.

Caveats: Grok Build's cloud and background agents only pick up project-level hooks, not global ones — desktop sessions on the machine still run the installed hooks. Antigravity installs analysis plus prompt-secrets but not Vortex context. Upgrading an older CLI migrates project-scoped agent configuration directories into global scope and removes them; you must be logged in, and on an install-script copy run `sonar update` afterwards. Per-repo Git hooks are not migrated.

## Project key auto-detection

Commands needing a project (`sonar analyze`, `sonar list issues`, Git pre-commit dependency-risks) resolve the key in this order when `--project` is omitted:

1. The repo config file — a committed binding written by `sonar link` (one link as `project`, several as `projects`); the CLI climbs from the current directory and uses the first file found, preferring `projects` when both exist. `sonar link services/api=api_project` adds or updates a directory while keeping other links.
2. A known project mapping recorded by a previous `sonar integrate` install in this repository or a linked worktree (CLI state under the CLI's per-user state directory).
3. `sonar-project.properties` — nearest-directory-wins climb, one file per module in a monorepo.
4. The SonarLint connected-mode file with the same nearest-directory walk.
5. Git `origin` remote — a server-side binding when the repo is linked on SonarQube (network lookup, last resort).

Run `sonar link list` to see the bindings that apply at, under, or enclosing a path as JSON, nearest first.

## Recommended setups

Laptop, per developer:

```bash
sonar auth login
sonar integrate claude       # or copilot, codex, grok-build, antigravity, opencode, devin, pi
sonar integrate git
```

This gives secrets blocking at three layers — AI reads, AI writes, and Git commits/pushes — and, with a Vortex subscription, adds Vortex analysis and context across every project. Antigravity installs analysis only.

Team rollout: pair the global per-machine integrations with a CI-side scan for what local hooks miss, e.g. `sonar analyze secrets .` (exits `51` on findings), using environment variables and the exit-code table.

## Troubleshooting hints the CLI prints

- **No project found** — partial SonarQube configuration, or logged in with a git remote that has no project binding: run `sonar link <projectKey>` from the project directory.
- **Vortex unavailable** for this connection (missing subscription, consumption limit, failed check, or a connection where Vortex does not apply): run `sonar auth status` and `sonar system status`.
- **Context binary not installed:** run `sonar integrate` for your agent.
- **Context command failed or returned no context:** `sonar auth status`, `sonar system status`, and the CLI debug logs.
- **Unexpected error:** the same two commands plus debug logs.

A directory with no SonarQube configuration stays quiet when you are not logged in, the repo has no git remote, or the remote lookup fails. Set the log file to `DEBUG` to record which discovery step found nothing (shared config, known mapping, local project files, or the git remote binding).
