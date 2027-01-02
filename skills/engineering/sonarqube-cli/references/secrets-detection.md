# Secrets detection

Sources: Secrets detection, Analyzing local changes, Allowlists. Verified against `sonar` 1.15.0.

`sonar analyze secrets` reads files or stdin and reports hardcoded credentials. It runs locally: no code leaves the machine for the scan itself, and it needs no SonarQube connection. It ships in three blocking layers, used in combination:

1. **Ad-hoc** — `sonar analyze secrets` on files, stdin, or the local change set.
2. **Git** — `sonar integrate git` installs a pre-commit or pre-push hook that blocks commits or pushes containing secrets.
3. **AI agent** — `sonar integrate <agent>` installs hooks that check prompts and file reads/writes before they reach the model, and block or redact.

## Scan modes

```bash
sonar analyze secrets src/config.ts                 # single file
sonar analyze secrets -- --help                     # file named "-..." : -- ends options
sonar analyze secrets src/ infra/                   # multiple paths / directory
cat .env | sonar analyze secrets --stdin             # standard input
sonar analyze secrets src/ infra/ --exclude src/generated --exclude src/vendor
sonar analyze                                       # full local change set (secrets + Vortex)
sonar analyze --staged
sonar analyze --file src/config.ts --file src/auth.ts
```

- `--exclude` takes exact paths or directory prefixes, repeatable; **wildcards are not supported**. Relative paths resolve from the current directory. It **replaces** the stored `secrets.exclude` for that scan (does not add), so repeat any configured paths you still need. It cannot be combined with `--stdin`.
- The 60-second scan cap means large repositories need specific paths and exclusions. Never pass `.` or a repository root when an AI agent initiates the scan.
- In a repository with no commits yet, the default change set is staged files from the index plus untracked, non-ignored files, so `sonar analyze` works before the first commit.
- A file whose extension is not in the inclusion list, and which has no assigned language, is never scanned. That layer is intentional: the goal is real leaked credentials, not every secret-like string.

## Output and exit codes

Clean run: a green checkmark row per scanned file, then `No secrets found · Nms`. Findings group by file with a warning marker; each line shows the description, masked value, and rule key, then `N secret(s) found · Nms`. Example observed on v1.15.0:

```
  !  sec_probe.txt
     [1]  line 1  Generic Secret  sk_**************************************  secrets:S6418
```

Diagnostics, progress, and the install of the analyzer binary go to stderr; findings go to stdout, so `> file` keeps the report clean. First use downloads and signature-verifies `sonar-secrets` in the CLI's per-user bin directory and caches it.

Exit codes: `0` clean, `51` findings. Advisory scan warnings (for example a custom-rules download failure) print as `Scan warning:` in text and do not change the exit code — a clean scan still exits `0`, a detection still exits `51`. In `--format json`, a scanner failure still returns valid JSON with `secrets.error` and exits `1`.

## Blocking at the Git layer

```bash
sonar integrate git                      # pre-commit by default
sonar integrate git --hook pre-push
sonar integrate git --hook pre-push --non-interactive
sonar integrate git --local              # this repo only (Husky / pre-commit / .git/hooks)
```

A native or Husky pre-push hook reads the commits being pushed and names the commit that introduced a secret; a pre-commit framework install scans working-tree copies of changed files. `--force` overwrites a hook not created by `sonar integrate git`. Hooks fail closed: if not authenticated, the analyzer binary is missing, or Git cannot list files, the commit or push is blocked (exit `1`) with a message telling you to run `sonar auth login` or re-run `sonar integrate`.

## Blocking at the AI agent layer

After `sonar integrate <agent>`, restart the agent. Attempts to access a file containing a secret are blocked with a reason. When a check cannot run or a secret cannot be redacted, the text is replaced rather than sent:

- Copilot CLI prompt hook and Codex tool-output hook: replaced with a notice starting `[SonarQube] Message blocked:`; the original is not sent.
- OpenCode and Pi: the read or message is blocked/replaced the same way, including when `sonar` is missing from `PATH`.
- Agent file-read hooks (Claude Code, Copilot file-read, Grok Build, Codex prompt, Antigravity, Devin): blocked with an agent-specific deny response.

Fail-open vs fail-closed nuance: scan errors during an otherwise healthy run (for example a network failure mid-scan) fail open on Claude Code, the Copilot file-read hook, Grok Build, the Codex prompt hook, Antigravity, and Devin. The Copilot prompt hook, Codex tool-output hook, OpenCode, and Pi replace the text instead. On Grok Build file-read hooks only exit code `2` is a deny; other non-zero exits are hook errors that fail open. The authentication/binary gate is separate from that scan-error path.

## Allowlisting known-safe values

```bash
sonar allowlist secrets show
sonar allowlist secrets add                 # interactive only; waits up to 30 minutes
sonar allowlist secrets remove <key>
sonar allowlist secrets remove -- -sample-token   # key starting with '-'
sonar allowlist secrets clear [--force]
```

`add` requires a human at a real terminal and cannot be run by an agent or script; there is no flag to skip that check, and when stdin is not a terminal it fails and says to open a terminal. `remove` needs no confirmation and fails if the key is absent. `clear` asks once at a terminal and needs `--force` when non-empty in a non-interactive run; it succeeds if already empty.

## Configuration and tuning

Store settings with `sonar config set` so they apply to every secrets scan, including `sonar analyze`, dependency-risk manifest checks, and Git/AI hooks:

| Key | Default | Effect |
| --- | --- | --- |
| `secrets.maxFileSize` | `1048576` (1 MB) | Max file size in bytes; `0` = no limit. The Git pre-push hook still skips files over 1 MB. |
| `secrets.exclude` | not set | Comma-separated exact paths or directory prefixes; no wildcards; relative to the Git repo root. |
| `secrets.disableTestFileDetection` | `false` | Scan detected test files and report findings as low-confidence. |
| `secrets.disableEntropyFilter` | `false` | Report low-entropy matches as low-confidence. |
| `secrets.disableKnownFakeSecretFilter` | `false` | Report known fake secrets (placeholders, repeated characters) as low-confidence. |
| `secrets.demoMode` | `false` | Disable all filters and scan test/docs/sample/template files; noisy, for demos and evaluations. |

```bash
sonar config set secrets.exclude "generated,vendor"
sonar config set secrets.maxFileSize 2097152
sonar config set secrets.disableTestFileDetection true
```

Most false positives are test fixtures that look like real provider credentials. Keep realistic-looking fixtures outside source (ignored files such as `.env.test`, or fixture directories outside a source tree), and prefer environment variables in tests even when the value is fake. If a finding is genuinely wrong, report it on the community forum secrets tag; detection is tuned from those reports. The analyzer is intentionally sensitive — a missed credential is worse than a caught fixture.
