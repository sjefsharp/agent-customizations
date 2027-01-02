# Output formats and exit codes

Sources: Output formats, Exit codes. Verified against `sonar` 1.15.0.

## Formats per command

| Command | Supported formats | Default |
| --- | --- | --- |
| `sonar list issues` | `json`, `toon`, `table`, `csv` | `json` |
| `sonar list projects` | `json`, `table` | `json` |
| `sonar list orgs` | `json`, `table` | `table` |
| `sonar quality-gate status` | `json`, `table` | `table` |
| `sonar analyze` / `analyze agentic` | `text`, `json` | `text` |
| `sonar analyze container` | `json`, `table` | `json` |
| `sonar analyze dependency-risks` | `json`, `toon`, `table` | `table` |
| `sonar analyze secrets` | none — text only | — |
| `sonar remediate` | none — interactive | — |
| `sonar api` | raw response body | — |
| `sonar auth status` | `text`, `json` | `text` |
| `sonar config get` | `text`, `json` | `text` |
| `sonar config list` | `text`, `table`, `json` | `text` |
| `sonar system status` | `text`, `json` | `text` |
| `sonar update status` | `text`, `json` | `text` |
| `sonar architecture current get` / `intended get` / `directives get` | `text`, `toon`, `json` | `text` on a terminal, otherwise `toon` |

`toon` is TOON (Token-Oriented Object Notation), a token-efficient, LLM-friendly serialization for piping into AI agents. `csv` is for spreadsheets and BI tools, with a header row.

### Choosing a format

- Reading in a terminal: `table` for `list issues`, `list projects`, `list orgs`, and `analyze container`; keep default `text` for `analyze`, `auth status`, `config get/list`, `system status`, `update status`. Use `table` on `config list` for a KEY/VALUE view.
- Scripts: `json`. Every command supporting it parses cleanly with `jq` and standard libraries; for `analyze`, JSON combines `secrets` and `agentic` into one object. For `analyze container`, the report is on stdout and diagnostics on stderr. For `dependency-risks`, progress is on stderr so parsers see only results.
- Spreadsheet/BI: `csv`.
- AI agent: `toon` — far fewer tokens than JSON, so more data fits the context window.

### JSON shapes worth knowing

- `sonar quality-gate status --format json` exposes `qualityGate.status` (`OK`, `ERROR`, `NOT_COMPUTED`, `NOT_APPLICABLE`) and `qualityGate.conditions[]` with a `breakdown` on failing coverage, duplications, issues, security, or dependency-risks conditions (up to `--top`, default 500). Breakdowns carry `category` and worst entries: coverage/duplications list files, issues/security list `file`/`line`/`key`/`rule`/`message`, duplications add `blockCount`/`duplicatesWith`, dependency-risks list `package`/`version`/`severity`/`type`/`key`/`vulnerabilityId`.
- A file or directory path uses `qualityGate.file` instead of `qualityGate.project`; an auto-detected branch/PR fills `qualityGate.branch` / `qualityGate.pullRequest`.
- `sonar list orgs --format json` returns `organizations[]`; `sonar list issues --format json` returns `issues[]`.
- `sonar config get --format json` and `config list --format json` include `value` only for a non-sensitive set key; sensitive keys report `sensitive` and `set` without `value`. Text/table print `***` (set) or `(not set)`.
- `sonar analyze --format json` returns `secrets`, `agentic`, and `messages` as described in the local-changes reference.

```bash
sonar list issues -p my-project --format table
sonar list issues -p my-project --format json | jq '.issues[] | select(.severity=="BLOCKER")'
sonar list issues -p my-project --format csv > issues.csv
sonar list issues -p my-project --format toon
sonar quality-gate status -p my-project --format json | jq '.qualityGate.status'
sonar list orgs --format json | jq '.organizations[] | select(.isActive)'
sonar auth status --format json
sonar system status --format json
sonar update status --format json
sonar config get log.level --format json
sonar config list --format json
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success: completed and, where applicable, nothing to report. `sonar remediate` also exits `0` when Remediation Agent is not eligible or not enabled (informational message). |
| `1` | Command failure: network, authentication, server error, or any unhandled problem. A secrets scanner failure during `sonar analyze --format json` also returns `1` and includes `secrets.error`. |
| `2` | Invalid options: conflicting/unknown flags or a missing required argument. |
| `51` | Findings or quality gate failure: `sonar analyze secrets` found secrets; `sonar analyze`/`agentic` reported issues on the change set; `analyze container` reached `--fail-on`; `quality-gate status` reported a failed gate. |
| `129` | Container scan interrupted by `SIGHUP`. |
| `130` | Interrupted: `Ctrl+C`, including during a container scan. |
| `143` | Container scan interrupted by `SIGTERM`. |

Exit `3` is not a SonarQube CLI code — it belongs to `sonar-scanner`. Seeing it means you ran the scanner.

`analyze container` adds: `0` below threshold, `1` scanner cannot run/invalid data/scan error, `51` at or above `--fail-on`, `129`/`130`/`143` on cancellation.


See script-patterns.md for copy-paste CI script patterns.