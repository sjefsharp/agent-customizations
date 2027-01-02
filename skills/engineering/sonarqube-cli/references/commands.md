# Command catalog

Source: the CLI's own `--help` surface and the machine-readable command manifest published by SonarSource (v1.15.0). Run `sonar <command> --help` for authoritative options and examples; this page is the map, not the spec.

## Setup

```
sonar init [--link <key>] [--bind] [--dry-run] [--non-interactive] [--dop-setting <string>] [folder...]
sonar auth login [-s <server>] [-o <org>] [--with-token]
sonar auth org [org]
sonar auth logout [-s <server>]
sonar auth status [--format <text|json>]
sonar link [<key|folder=key>...]
sonar link list [--path <path>] [--pattern <regex>] [--page <n>] [--page-size <1-100>]
sonar import [--repo <slug>]... [--all] [--regex <pattern>] [--dop-setting <key>]
             [--monorepo <slug>] [--project <key[=name]>]... [--projects-file <json>] [--non-interactive]
```

- `init` signs in, selects a Cloud organization or a Server DevOps setting, and links an existing project or creates one bound to the repository. Safe to re-run. Folders must be in the same Git repo; `=key` links an existing project and fails if it is absent; `--bind` creates missing projects; `--dry-run` previews; `--non-interactive` never prompts and stops with a hint when it needs an answer.
- `auth org` switches the active Cloud organization without logging in again. `auth logout --server` clears all saved connections for that hostname.
- `link` writes/updates the repo config file (`project` for one link, `projects` for several; the CLI climbs from the current directory and uses the first file found, preferring `projects` when both exist). `link list` prints JSON, nearest first, filtered by `--pattern`.
- `import` is beta: DevOps platform repositories into Cloud/Server. `--repo` and `--all`/`--regex` are mutually exclusive; `--monorepo` requires `--project` and/or `--projects-file`; project keys must be unique organization-wide.

## Guide

```
sonar context [action] [args...]
sonar architecture|arch current get [-p <key>] [--summary] [--component <node>] [--depth <n>]
                                 [--from <src>] [--to <dst>] [--page <n>] [--page-size <n>]
                                 [--language <lang>] [--format <text|toon|json>]
sonar architecture|arch intended get [-p <key>] [--component <group>] [--depth <n>]
                                     [--language <lang>] [--format <text|toon|json>]
sonar architecture|arch intended set [--file <json>] [--dry-run] [-p <key>]
sonar architecture|arch directives get [--id <uuid>] [-p <key>] [--format ...] [--page] [--page-size]
sonar architecture|arch directives set [--file <json>] [--dry-run] [-p <key>]
sonar architecture|arch findings get [-p <key>] [--category] [--type] [--language]
                                     [--format ...] [--page] [--page-size]
sonar architecture|arch install-skill          # deprecated since 1.14.0; use `sonar integrate <agent>`
```

`current get` graphs cap at 150 nodes, 20 dependencies, and 5 feedback pairs across languages; `--summary` returns finding counts and coverage per language instead of a graph; `--from`/`--to` require each other and paginate dependencies (default 20, max 20). `intended set` replaces the intended architecture with a file shaped like `intended get --format json`; `--dry-run` validates and shows removals first. `--language` exports are CLI-only and cannot be passed to the MCP `architecture_set`. `directives set` takes a JSON object with `create`, `update`, and `delete` arrays.

`context` augments an AI agent with codebase context (Vortex). See the integrations page for its failure hints.

## Verify

```
sonar analyze [--staged] [--file <path>]... [--base <ref>] [--depth <STANDARD|DEEP>]
              [--project <key>] [--format <text|json>]
sonar analyze agentic [--file <path>]... [--staged] [--base <ref>] [--branch <branch>]
                     [-p <key>] [--force] [--depth <STANDARD|DEEP>] [--format <text|json>]
sonar analyze secrets [--stdin] [--exclude <path>]... [paths...]
sonar analyze container <image> [--container-engine <docker|podman>] [--registry <r>]
                              [--repository <repo>] [--tag <t>] [--timeout-secs <n>]
                              [--fail-on <none|info|low|medium|high|blocker>] [--format <json|table>]
sonar analyze dependency-risks [-p <key>] [--format <json|toon|table>]
                              [--statuses <raw|active|to_fix|all>] [--min-severity <level>]
sonar quality-gate|qg status [-p <key>] [--format <json|table>] [--branch <b>]
                            [--pull-request <pr>] [--all] [--category <c>] [--top <n>] [file]
sonar list issues [-p <key>] [--statuses <csv>] [--severities <csv>] [--format <json|toon|table|csv>]
                 [--branch <b>] [--pull-request <pr>] [--file <path>] [--new-code]
                 [--page-size <1-500>] [--page <n>]
sonar list projects [-q <query>] [--format <json|table>] [--page <n>] [--page-size <1-500>]
sonar list orgs|org [--format <json|table>] [--page <n>] [--page-size <1-500>]
sonar api <method> <endpoint> [-d <json>] [--verbose]
sonar allowlist secrets show|add|remove <key>|clear [--force]
```

Notes:

- `analyze` with no subcommand runs every supported analysis on the change set: local secrets plus Vortex (subscription required). `agentic` runs server-side Vortex only, with no local secrets scan; it is the only variant accepting `--branch`.
- `secrets` has no `--format`; text only. It exits `51` on findings, `0` when clean, and honors a 60-second scan cap.
- `container` defaults: `--fail-on high`, `--timeout-secs 300`, `--format json`. Values for `--fail-on` are case-insensitive; `none` disables the threshold.
- `dependency-risks` `--statuses` accepts raw statuses (`new`, `open`, `confirm`, `accept`, `safe`, `fixed`) or presets `active` (`new,open,confirm`), `to_fix` (`new,open,confirm,accept`), `all` (adds `safe,fixed`); presets and raw values combine as a union. `--min-severity` is `BLOCKER|HIGH|MEDIUM|LOW|INFO`.
- `quality-gate status` exits `51` on failure. Without `--branch`/`--pull-request` it auto-detects a PR when exactly one matches, else a non-default branch with analysis, else the default branch. A file/directory path makes exit `51` mean that path has failing conditions, and `0` also covers `[· Not applicable]`.
- `list issues` defaults to statuses `OPEN,CONFIRMED`; severities depend on mode (MQR: INFO/LOW/MEDIUM/HIGH/BLOCKER; Standard: INFO/MINOR/MAJOR/CRITICAL/BLOCKER). `--file` takes a full path from the project root or a name when unique.
- `api` takes a method and endpoint path; `-d/--data` is a JSON string that the tool formats as form data or JSON body; `-v/--verbose` prints request/response detail. It returns the raw response body, so it has no `--format`.
- `allowlist secrets add` is interactive only (no flag skips the terminal check); `clear` needs `--force` when non-empty and non-interactive.

## Solve and CLI

```
sonar remediate [-p <key>] [--issues <key1,key2,...>]        # max 20; required when stdin is not a TTY
sonar config get [--format <text|json>] <key>
sonar config list [--format <text|table|json>] [--only-set]
sonar config set <key> [value]
sonar config unset <key>
sonar system status [--format <text|json>]
sonar system reset [--force] [--all]
sonar update [--force]
sonar update status [--format <text|json>]
sonar stats [--json] [--full]                                # beta
```

`remediate` prompts for eligible issues interactively; `--issues` is mandatory without a TTY and caps at 20 keys per invocation. `config list --only-set` limits output to keys that have a value; sensitive keys report `sensitive` and `set` and omit `value` in JSON. `system reset --all` also removes configuration, including network and telemetry. `stats` is beta and shows what the CLI caught or prevented.

`update` and `update status` differ: `update` installs, `status` only checks. `--force` on `update` reinstalls even when current and never touches a non-install-script copy.
