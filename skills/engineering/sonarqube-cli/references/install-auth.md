# Install, authenticate, and maintain

Sources: Quickstart guide, Environment variables, Updating the CLI, System diagnostics. Verified against `sonar` 1.15.0 on this machine.

## Install

| Method | Command | Binary location | Upgrade |
| --- | --- | --- | --- |
| Homebrew (macOS/Linux) | `brew install sonarqube-cli` | managed by cask | `brew upgrade --cask sonarqube-cli` |
| Mise | `mise use -g sonarqube-cli@latest` | global mise config | via Mise (`mise upgrade`) |
| Install script (bash/zsh) | `curl -o- https://raw.githubusercontent.com/SonarSource/sonarqube-cli/refs/heads/master/user-scripts/install.sh \| bash` the installer's per-user bin directory, appended to shell profile | `sonar update` |
| Install script (PowerShell) | `irm https://raw.githubusercontent.com/SonarSource/sonarqube-cli/refs/heads/master/user-scripts/install.ps1 \| iex` | `%LOCALAPPDATA%\sonarqube-cli\bin\`, user PATH updated | `sonar update` |
| Chocolatey (Windows) | `choco install sonarqube-cli` | Chocolatey PATH | `choco upgrade sonarqube-cli`; remove with `choco uninstall sonarqube-cli` |
| Direct download | zip from `https://binaries.sonarsource.com/?prefix=Distribution/sonarqube-cli/`, add the binary directory to `PATH` | wherever you extract | replace the binary manually |

Notes:

- `sonar update` updates only the install-script copy. On Homebrew, Mise, or a manually placed binary it exits with an error instead of installing a second copy.
- The installer skips PATH instructions when the install directory is already on `PATH`; otherwise restart the terminal.
- Mise support was added in May 2026. `sonarqube-cli not found in mise tool registry` means mise is older than 2026.5: run `mise self-update`.
- The Windows release binary is Authenticode-signed.
- **macOS Intel is not supported** — only a `macos-arm64` binary ships. Apple Silicon works natively.
- Supported OS/architectures: Linux x86-64 and ARM64, macOS ARM64, Windows x86-64.

Verify with `sonar --version` (this machine reports `1.15.0`). `command not found` means the PATH step did not run; open a new terminal.

## Authentication modes

1. **Interactive (recommended for personal use).** `sonar auth login` opens a browser, logs in to SonarQube, and stores the generated **user** token in the system keychain.
2. **Existing token.** `sonar auth login --with-token` reads a token from stdin and stores it in the keychain, no browser. Use for CI containers and headless machines, or when you already have a token.
3. **Environment variables.** See below. The CLI uses them immediately when the combination is valid and ignores the saved connection.

`sonar init` runs `sonar auth login` for you. Only a **user token** works: project, global, and scoped organization tokens fail during setup and make the CLI malfunction.

WSL has no keychain access, so `sonar auth login` is unusable there — use environment variables.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `SONARQUBE_CLI_TOKEN` | User token; required for env-var auth | — |
| `SONARQUBE_CLI_ORG` | SonarQube Cloud organization key | — |
| `SONARQUBE_CLI_SERVER` | Server URL (absolute http/https with host; path, port, trailing slash allowed) | `https://sonarcloud.io` when `SONARQUBE_CLI_ORG` is set |

Valid combinations:

- Cloud EU: `SONARQUBE_CLI_TOKEN` + `SONARQUBE_CLI_ORG` (server defaults to `https://sonarcloud.io`).
- Cloud US: add SONARQUBE_CLI_SERVER=https://sonarqube.us to the pair.
- Cloud AU: add SONARQUBE_CLI_SERVER=https://sonarqube.au — requires CLI 1.14.0 or newer.
- Server: `SONARQUBE_CLI_TOKEN` + `SONARQUBE_CLI_SERVER`.

Validation: a bad scheme, embedded credentials, or control characters (newline, tab) exit `2`; with `SONARQUBE_CLI_ORG` set, a host other than `sonarcloud.io`, `sonarqube.us`, or `sonarqube.au` exits `2` and lists valid hosts.

`SONAR_TOKEN`, `SONAR_AUTH_TOKEN`, `SONARQUBE_SOURCE_DIR`, and `headerFormat` belong to the SonarScanner CLI, not this one. Use the `SONARQUBE_CLI_*` names.

### Precedence

1. Environment variables, when a valid combination is set, win over everything.
2. The saved keychain connection from `sonar auth login` is used otherwise.
3. Neither available: authentication error.

If `SONARQUBE_CLI_TOKEN` is set without its required pair, the CLI warns and falls back to step 2. Env-var credentials are used for that command only: nothing is written to the CLI's state file, and the token is never stored in the keychain. A saved login stays in place; the next command without the variables uses it again.

`sonar auth status` and `sonar system status` read the variables directly. `sonar auth logout` does not unset them — it removes the saved token while variables are in use, and reports already logged out when no saved login exists.

Running `sonar auth login` while variables are set warns and asks whether to continue (default **No**); declining cancels before contacting the server. Continuing saves the token to the keychain but does not use it until you unset the variables. `sonar auth login --with-token` does not prompt: it fails until the variables are unset.

An earlier environment-only connection is removed by the next command; run `sonar auth login` again when no longer authenticated.

## CI injection

See ci-injection.md for GitHub Actions, GitLab CI, and PowerShell examples.
`sonar analyze secrets` exits `51` when a secret is found, failing the job by default.

## Configuration keys

`sonar config list` prints every key with its value (or `(not set)`); `sonar config set <key> [value]`, `sonar config unset <key>`, `sonar config get <key>`. Sensitive keys print `***` in text/table output and omit `value` from JSON.

- `network.proxy.http`, `network.proxy.https`, `network.proxy.noProxy`, `network.tls.caCert`, `network.tls.clientCert`, `network.tls.clientKey`, `network.tls.clientPassphrase`
- `log.level`, `mcp.transport`, `mcp.container.network`, `mcp.container.addHost`, `mcp.container.serverUrl`, `mcp.container.autoNetwork`
- `secrets.maxFileSize` (bytes, `0` = no limit; default 1048576), `secrets.exclude` (comma-separated exact paths or directory prefixes, no wildcards, relative to the Git repo root)
- `secrets.disableTestFileDetection`, `secrets.disableEntropyFilter`, `secrets.disableKnownFakeSecretFilter`, `secrets.demoMode` (all `false` by default)
- `telemetry.enabled`, `stats.enabled`


## Update, reset, diagnostics

- `sonar update` — install-script copy only; `--force` reinstalls even when current; does not touch non-install-script copies. The hidden `sonar self-update` alias (deprecated since 1.4) still checks with `--status` only; use `sonar update`.
- `sonar update status` — checks without installing, works from any install; `--format json` returns `currentVersion`, `latestVersion` (no build number, no `v` prefix), `upToDate`. Text prints `Already up to date` or `Update available` plus the right upgrade hint (Homebrew, install script, or your organization/package manager).
- `sonar system status` — auth, installed binaries, integrations, network config, cache paths, MCP transport/endpoint, Vortex entitlement.
- `sonar system reset [--force] [--all]` — removes tokens, binaries, integrations, cached files, and local stats; `--all` also removes `sonar config` (network and telemetry). Non-interactive needs `--force`.

Upgrading migrates project-scoped agent configuration directories into global scope and removes them; you must be logged in, and on an install-script copy run `sonar update` afterwards. Git hooks installed per-repo are not migrated.

## Login error cases

- **Organization not accessible with the token.** `sonar auth status` exits `1`; text says the token resolves no membership for that organization; JSON sets `status` to `organization_inaccessible`. Ask an org admin to add the account or check which account the token belongs to.
- **Login rejects an organization you do not belong to.** Cloud browser login and `--with-token` exit `1` with `You are not a member of organization '<key>'.` An interactive login with no organization offers to create one; declining fails and tells you to join an organization. A browser login that cannot prompt says `You are not a member of any organization.` If project configuration names an org you do not belong to and you omit `--org`, login warns and continues with your memberships; with a saved login and a mismatching `--org` it prints `Your account isn't a member of '<key>'.` and, in a terminal, asks whether to sign in with a different account.
- **API returns HTTP 400.** The CLI prints the API error message, or asks you to check request parameters; on Cloud it also points at the organization key. More detail: the CLI's Help page.

