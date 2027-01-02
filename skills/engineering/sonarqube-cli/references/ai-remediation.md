# AI remediation

Source: AI remediation. Verified against `sonar` 1.15.0.

`sonar remediate` asks the Remediation Agent to propose a fix for issues it considers **eligible**. You choose which issues (interactively or by passing keys), and the CLI returns the agent's suggested change. The CLI never pushes anything: you review, apply, edit, or discard the change.

## Prerequisites and gating

- CLI installed and authenticated against SonarQube Cloud, or SonarQube Server 2026.5 Enterprise/Data Center.
- Your organization is subscribed to Remediation Agent: Cloud Team (annual) or Enterprise, or Server 2026.5 Enterprise/Data Center.
- You know the project key, or run from a directory where it auto-detects.

When the agent is unavailable the CLI prints an informational message with a product link and exits `0`; when the organization is eligible but the feature is not enabled, it says to contact your administrator and also exits `0`. These are non-fatal so scripts and agents can continue without treating access gaps as failures. On Cloud the CLI checks project-to-organization membership before that eligibility check: a different organization exits `1` and names it (`sonar auth org <org>` to switch), and a missing or inaccessible project exits `1` suggesting `sonar list org`. Server skips that check.

## Interactive

Run inside the project directory to pick from a list of eligible issues. The server decides eligibility — only issues the remediation agent can fix are shown.

```bash
sonar remediate --project <YourProjectKey>
```

## Non-interactive

For scripts and CI, pass issue keys directly. Up to 20 keys per invocation; `--issues` is **required** when stdin is not a TTY (CI, SSH without a TTY, runners) — the command fails fast rather than waiting for input.

```bash
sonar remediate --project <YourProjectKey> --issues key-1,key-2,key-3
```

Get keys from `sonar list issues`:

`sonar remediate` accepts at most 20 keys per call, so batch the result set:

```bash
mapfile -t keys < <(sonar list issues --project my-org_my-app --severities BLOCKER --format json | jq -r '.issues[].key')

for ((i = 0; i < ${#keys[@]}; i += 20)); do
  batch=$(printf '%s,' "${keys[@]:i:20}")
  sonar remediate --project my-org_my-app --issues "${batch%,}"
done
```

## Submission failures

If the agent cannot process the selected issues, the CLI exits `1` and reports the reason:

- **None processable:** it lists possible causes — file-level issues, unsupported rules, or issues already closed. Select other issues and retry.
- **Insufficient privileges, missing agent app, or AI Agent not enabled:** it reports that Remediation Agent is not enabled for your organization and links more information.
- **Other failures:** server response details are included for troubleshooting.

## Override the project

When auto-detection picks the wrong project (for example a repository mapped to several Cloud projects), pass `--project` explicitly. `sonar link` persists a binding instead.

```bash
sonar remediate --project my-org_specific-project
```

## From an AI agent

With a Claude Code, Copilot CLI, Codex, Grok Build, or Antigravity integration installed, the agent can call `sonar remediate` itself. Example prompt: "List the BLOCKER issues in `my-org_my-app`, pick the top three, and run `sonar remediate` on them."

## Use and review

`sonar remediate` suits clearly scoped, well-defined issues — a specific rule violation on a single function — as an AI-generated starting point. For sweeping refactors, treat the output as a suggestion and review it carefully before applying. Prefer feeding it a small, known set of keys (for example the BLOCKERs from `sonar list issues`) over a whole project.
