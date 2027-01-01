# Dependency risks and container scans

Sources: Software Composition Analysis (SCA), Scanning container images. Verified against `sonar` 1.15.0.

## `sonar analyze dependency-risks`

Scans the project's open-source dependencies for vulnerabilities, malware, and prohibited licenses with SonarQube's SCA engine. Available on SonarQube Cloud with Advanced Security (SCA enabled on the project) and on SonarQube Server 2026.4+ with Advanced Security licensed and SCA enabled. It analyzes an **existing** project key and does not create one.

### Prerequisites

- CLI installed and authenticated.
- A connection where Advanced Security with SCA is enabled: Cloud organization on a plan including Advanced Security with SCA enabled on the project, or Server 2026.4+ with Advanced Security licensed and SCA enabled.
- The project exists on the server.

On first use the CLI downloads `sca-scanner-cli` and `sonar-secrets` from `binaries.sonarsource.com` and caches them in the CLI's per-user bin directory; later runs reuse the cache. Delete a cached file to force re-download. The downloaded scanner is verified before use.

### Run it

```bash
sonar analyze dependency-risks                                   # from a directory one project covers
sonar analyze dependency-risks --project <YourProjectKey>        # from the repo root, linked project
```

Run from a directory that one SonarQube project covers; the scan reads manifests from that project's root, starting in a subdirectory is fine. Omitting `--project` auto-detects the project and prints `Using auto-detected project key: …` to stderr. In a repo using the config file written by `sonar link`, the current directory must belong to exactly one project: zero or several matches exit `1` with `Could not determine a single SonarQube project for <path>.` and point at `sonar link list`. Nested project directories are not supported. On Cloud the CLI also checks that the project belongs to the active organization: a different organization exits `1` and names it (run `sonar auth org <org>`); a missing or inaccessible project exits `1` and suggests `sonar list org`. Server skips that check. A key that is not linked scans the current directory instead.

### Flow

1. Resolve the project (auto-detected or `--project`), scan from its root, and verify authentication and that SCA is enabled.
2. Discover dependency manifests and lock files under the project root and pre-scan them for hardcoded secrets; if found, abort and list each finding (file, line, masked value).
3. Download `sca-scanner-cli` or reuse the cache.
4. Fetch the project's analysis settings (`sonar.exclusions`, `sonar.sca.*`) from the server.
5. Collect the dependency graph from local manifests and lock files.
6. Send the snapshot to SonarQube for analysis.
7. Print unresolved dependency risks.

Progress updates go to stderr (`synchronizing settings`, `discovering manifests`, `scanning manifests for secrets`, `analyzing dependency risks`) — animated spinners on a TTY, plain one-line messages in CI. The final results go to stdout, so `--format json`/`toon` piped into another tool stays clean. If SCA is not enabled, the command exits immediately rather than producing empty results.

### Filters

```bash
sonar analyze dependency-risks --statuses active
sonar analyze dependency-risks --statuses new,confirm
sonar analyze dependency-risks --statuses active,safe
sonar analyze dependency-risks --min-severity HIGH
```

`--statuses` accepts raw statuses (`new`, `open`, `confirm`, `accept`, `safe`, `fixed`) or presets `active` (`new,open,confirm`), `to_fix` (`new,open,confirm,accept`), `all` (adds `safe,fixed`); presets and raw values combine as a union. `--min-severity` is `BLOCKER|HIGH|MEDIUM|LOW|INFO`, default all severities. Formats: `json`, `toon`, `table`.

### Blocking risks at commit

```bash
sonar integrate git          # choose the recommended set (includes pre-commit dependency-risks when SCA is available)
# or customize and decline it; non-interactive runs enable it automatically
sonar hook git-pre-commit --dependency-risks
```

## `sonar analyze container`

Scans a local Docker or Podman image, a Docker/OCI `.tar` archive, or an OCI layout directory with SonarQube Advanced Security on SonarQube Cloud.

```bash
sonar analyze container my-app:1.4.0
sonar analyze container ./my-image.tar
sonar analyze container ./my-image-layout
sonar analyze container my-app:1.4.0 --container-engine podman
sonar analyze container ./my-image.tar --registry registry.example.com --repository team/my-app --tag 1.4.0
sonar analyze container my-app:1.4.0 --fail-on high
sonar analyze container my-app:1.4.0 --fail-on none
sonar analyze container my-app:1.4.0 --timeout-secs 600
sonar analyze container my-app:1.4.0 > container-scan.json
```

Image references must already exist in the selected engine; pass `--container-engine docker|podman` to choose the exporter. `--registry`, `--repository`, and `--tag` override metadata sent to the scanner (useful when an archive lacks a tag). Archives and OCI layouts need no running container engine. The command works outside a Git repository and needs no linked project.

Prerequisites: Cloud authentication with an organization, an organization with Advanced Security container scanning, and Docker/Podman installed when scanning an image reference (not for archives). A Server connection, or Cloud without an organization, fails before the scanner is downloaded. The scanner is downloaded on first use, cached with the other CLI binaries, and verified.

### Threshold and output

`--fail-on` accepts `none`, `info`, `low`, `medium`, `high`, `blocker` (case-insensitive), default `high`. `--timeout-secs` is a positive integer per scanner operation, default `300`.

Default `json` writes the report to stdout; diagnostics, progress, and scanner warnings go to stderr, so redirection captures only the report. The JSON contains `issues` (severity, package, version, vulnerability, CVSS when available), `errors`, `configuration` (image input, threshold, timeout, metadata overrides), and `exitCode`. `--format table` groups risks by package and summarizes affected packages, total risks, and risks at or above the threshold; a partial result is marked incomplete, and an organization adds a link to the container images page in Cloud.

### CI and exit codes

```bash
export SONARQUBE_CLI_TOKEN="$CI_SONARQUBE_CLI_TOKEN"
export SONARQUBE_CLI_ORG="$CI_SONARQUBE_CLI_ORG"
sonar analyze container ./my-image.tar --tag 1.4.0 > container-scan.json
```

Point `SONARQUBE_CLI_SERVER` at the US endpoint for a US region Cloud connection. `0` when the scan completes below the threshold, `1` when the scanner cannot run, returns invalid data, or reports a scan error, `51` when a finding reaches `--fail-on`, and `129`/`130`/`143` when canceled by `SIGHUP`/`SIGINT`/`SIGTERM`.
