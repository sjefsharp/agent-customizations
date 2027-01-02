---
name: sonarqube-cli
description: Use when installing or operating the SonarQube CLI from terminals, CI pipelines, and AI coding agents to scan secrets and dependencies, analyze local changes, integrate agents and Git, and script output with exit codes.
license: MIT
metadata:
  hermes:
    tags:
      - SonarQube
      - CLI
      - DevSecOps
      - AI Agents
    author: Hermes
    version: 0.1.0
---

# SonarQube CLI (`sonar`)

The `sonar` companion for SonarQube Cloud and SonarQube Server: secrets scanning, local-change analysis, issue and quality-gate lookup, Web API calls, and wiring into AI agents and Git. It authenticates with a user token, a keychain login, or environment variables, and gates on exit codes. It is not the SonarScanner CLI (`sonar-scanner`), which ingests full projects in CI and is the source of truth for branch and PR analyses; `sonar analyze` previews the local change set.

## When to Use

- "Make full use of `sonar`" or "how do I use the SonarQube CLI" — start here.
- "Scan for secrets" / "block before commit or push" — `sonar analyze secrets`, `sonar integrate git`.
- "Check uncommitted changes" / "run server-side Vortex analysis" — `sonar analyze`, `sonar analyze agentic`.
- "List issues / quality gate / Web API / fix with an agent" — `sonar list`, `sonar quality-gate status`, `sonar api`, `sonar remediate`.
- "Wire into an AI agent or Git", or "CI without a browser login" / "unexpected exit code" — `sonar integrate <agent>`, env vars, exit codes.

## Prerequisites

- `sonar` installed; `sonar --version` reports `1.15.0` on this machine (paths in `references/install-auth.md`).
- A **user token**, not a project, global, or scoped organization token; the CLI refuses the others.
- SonarQube Cloud account, or SonarQube Server 2025.1 or newer; OS: Linux x86-64/ARM64, macOS ARM64 only (Intel unsupported), Windows x86-64.
- Extra gates: Vortex subscription for `agentic`, Advanced Security for SCA/containers, Remediation Agent access for `remediate`.

## How to Run

Invoke through the `terminal` tool. Canonical first run:

```bash
sonar --version
sonar auth login
cd your-repo && sonar init
sonar analyze secrets src/config.ts
sonar analyze --staged
```

Scripts and CI skip the browser: set `SONARQUBE_CLI_TOKEN` plus `SONARQUBE_CLI_ORG` (Cloud) or `SONARQUBE_CLI_SERVER` (Server), then gate on exit codes.

## Quick Reference

- `sonar analyze` (no subcommand: secrets + Vortex change set), `agentic`, `secrets`, `container <image>`, `dependency-risks`.
- `sonar list issues|projects|orgs`, `quality-gate status`, `api <method> <endpoint>`, `remediate`, `init`, `integrate <target>`, `link list`; aliases `qg`, `org`, `arch`.

## Procedure

1. Install and verify: `sonar --version`. A manually placed binary is not upgraded by `sonar update`.
2. Authenticate: `sonar auth login` (browser, token to keychain) or `sonar auth login --with-token` piping a token; CI uses env vars. `sonar auth status` confirms.
3. Connect: `cd repo && sonar init` signs in, picks a Cloud organization, links or creates a project bound to the repo, and offers agent setup; re-running is safe. Scripts use `--non-interactive`, `--link <key>`, or `<folder>=<key>`.
4. Scan: `sonar analyze secrets <paths>` needs no connection; then `sonar analyze` for secrets plus Vortex. Inspect with `sonar list issues` and `sonar quality-gate status`.
5. Automate: branch on exit codes (`0` clean, `51` findings/gate failure, `1` failure, `2` bad flags); `--format json` for scripts, `toon` for agents, `csv` for spreadsheets. Progress goes to stderr.
6. Integrate and fix: `sonar integrate <agent>` for hooks, MCP, and Vortex where subscribed; add `sonar integrate git` with `--local` under Husky or pre-commit. `sonar remediate` returns a suggested change and never pushes.

## Pitfalls

- **Wrong product or token:** exit `3` belongs to `sonar-scanner`, and project/global/org-scoped tokens fail — only a user token works.
- **Env vars win silently:** a valid `SONARQUBE_CLI_TOKEN` pair overrides the keychain, serves that command only, and is never persisted; `sonar auth logout` does not unset them. WSL has no keychain, so use env vars.
- **`--exclude` replaces, not adds:** it overrides stored `secrets.exclude`, so repeat paths you still need; no wildcards; incompatible with `--stdin`.
- **Scans time out:** `sonar analyze secrets` stops after 60s — pass specific paths and `--exclude`; never hand `.` or a repo root to an AI agent.
- **`sonar update` scope:** only the install-script copy; Homebrew, Mise, and manual installs need their own upgrade path.
- **Non-fatal gaps:** `sonar remediate` exits `0` with a message when Remediation Agent is ineligible or disabled — handled, not successful remediation.
- **Dependency scans need an existing project** and a directory mapped to exactly one project; ambiguity or nesting exits `1`, and nesting is unsupported.
- **Container scans are Cloud-only** with Advanced Security and fail before downloading the scanner; signals give `129`/`130`/`143`.
- **Deprecations:** `architecture install-skill` (1.14.0), hidden `self-update` (1.4), `--global` on `integrate` subcommands (1.9.0).
- **Large diffs** above 50 files prompt: use `--force` or `--format json`. `allowlist secrets add` needs a real terminal and can wait 30 minutes; non-interactive `clear` needs `--force`.

## Verification

```bash
sonar --version                              # v1.15.0
sonar config list | wc -l                    # 22 unconfigured keys
sonar system status                          # healthy plus auth/network/cache/MCP/Vortex sections
printf 'hello\n' | sonar analyze secrets --stdin; echo $?          # 0
printf 'API_KEY=sk_test_51H8xQ2mXk9pLmN4rTvW7yZ1bC3dF6gHj\n' > /tmp/probe.txt
sonar analyze secrets /tmp/probe.txt >/dev/null 2>&1; echo $?       # 51; synthetic key, never commit
```

Clean is `0`, detection is `51`, a scan warning leaves the code unchanged.

## References

Load on demand with `skill_view(name="sonarqube-cli", file_path="references/<file>")`.

- `references/install-auth.md` — install per OS, auth modes, credential precedence, CI injection, update/reset, config keys, login errors.
- `references/commands.md` — full command catalog: usage lines, arguments, options that matter.
- `references/secrets-detection.md`, `references/local-changes.md` — secrets blocking layers, scan modes, `--exclude` semantics, allowlists, tuning, and fail-closed hooks; change-set flags, depth defaults, large-diff protection, project mapping, ignored files, and JSON shape.
- `references/sca-container.md` — `dependency-risks` flow and filters, then container inputs, thresholds, output, CI, failures.
- `references/ai-remediation.md` — eligibility, interactive vs non-interactive, the 20-issue cap, exit codes, review discipline.
- `references/integrations.md` — agents, global vs local scope, detection, project-key auto-detection, recommended setup.
- `references/output-exit-codes.md` — formats per command with defaults, selection rules, full exit-code table, script patterns.
- `references/ci-injection.md` — GitHub Actions, GitLab CI, and PowerShell token-injection examples; `references/script-patterns.md` — copy-paste CI patterns for failing on findings, distinguishing clean from broken, and tolerating Ctrl+C.
