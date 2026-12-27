# Installation contract — Archi + jArchi (deterministic, idempotent, reproducible)

Detailed knowledge behind SKILL.md §9c. The executable procedures live in `scripts/`; this file is the contract and provenance record. Do not create a competing implementation here.

## Table of contents

- [1. Supported environment and pinned versions](#1-supported-environment-and-pinned-versions)
- [2. Required dependencies and build tooling](#2-required-dependencies-and-build-tooling)
- [3. Source checkout, revision selection and licensing/provenance](#3-source-checkout-revision-selection-and-licensingprovenance)
- [4. Build and packaging (verified procedure)](#4-build-and-packaging-verified-procedure)
- [5. Plugin installation, discovery and configuration](#5-plugin-installation-discovery-and-configuration)
- [6. Headless execution (Xvfb) and process lifecycle](#6-headless-execution-xvfb-and-process-lifecycle)
- [7. Build reproducibility (functional vs byte-identical)](#7-build-reproducibility-functional-vs-byte-identical)
- [8. Verification results and status matrix](#8-verification-results-and-status-matrix)
- [9. Known operational limitations and mitigations](#9-known-operational-limitations-and-mitigations)
- [10. Boundaries and non-goals](#10-boundaries-and-non-goals)
- [11. Isolated upgrade to 5.12.1 (later assessment)](#11-isolated-upgrade-to-5121-later-assessment)

## 1. Supported environment and pinned versions

**Supported target (verified):** Omarchy/Arch Linux (Arch kernel 7.3.10). Do not claim support for other OS/distributions unless independently verified.

| Component | Pinned version / value | Provenance |
|---|---|---|
| Archi application | **5.8.0** (build `202602181035`) | Official archimatetool distribution; executable `/opt/archi/Archi` (Eclipse RCP launcher) |
| Verified newer version | **5.12.1** (build `202612081119`) user-local | Isolated user-local install with rebuilt jArchi 1.12.0, verified in a later assessment; system `/opt/archi/Archi` remains 5.8.0. Not a drop-in replacement; verify against the new platform. |
| Native CLI application id | `com.archimatetool.commandline.app` | `--help` registers providers under it |
| Bundled JRE | Temurin 21.0.9 at `/opt/archi/jre` (`-Dosgi.requiredJavaVersion=21` in `Archi.ini`) | Shipped with Archi 5.8.0 |
| jArchi | **1.12.0**, source commit `9d9fe22f203561a7d24732fd90ea8fb71ee0328b` (`v1.12.0-5-g9d9fe22`, a year-bump delta) | Official repo github.com/archimatetool/archi-scripting-plugin, MIT licence |
| jArchi bundles | `com.archimatetool.script.jar` (main, GraalJS) + `com.archimatetool.script.commandline.jar` (`script.runScript` provider) | Built from source, installed in `~/.archi/dropins` |
| CommonJS root | `~/Documents/Archi/scripts` | jArchi 1.12 requires it or scripts fail with "Invalid CommonJS root folder" |
| Dropins | `~/.archi/dropins` (per-user) | Plugin discovery; back up before overwriting |

Pinned source revision: the abbreviated `9d9fe22` resolves to full SHA `9d9fe22f203561a7d24732fd90ea8fb71ee0328b`. The 5.8.0 bootstrap manifests require `Require-Bundle: Archi 5.8.0, com.archimatetool.commandline 5.8.0`; the 5.12.1 isolated build uses the corresponding 5.12.1 platform versions. Rebuild rather than copying jars across versions.

## 2. Required dependencies and build tooling

No new system dependencies beyond what the official Archi 5.8.0 distribution already ships:

- **JDK/javac** to compile (the pinned jArchi build uses the JDK; the runtime uses Archi's bundled JRE 21).
- **The 208 Archi platform JARs** (the upstream build resolves them from the installed Archi 5.8.0 plugins/target).
- **GraalJS** (bundled inside the jArchi main bundle; no separate install).
- **commons-cli 1.5.0** (Apache-2.0), bundled into the commandline provider jar.
- **Eclipse BND / tycho** build tooling via the upstream build (used to produce the OSGi manifests; the offline `jar cfm` path reproduces the same two bundles with real manifests).
- **Xvfb + xvfb-run** for headless execution (SWT/GTK requires a display; `xvfb-run -a` works with `DISPLAY` unset).

No paid subscriptions, donations, purchases, proprietary build dependencies, or the NLDD Archi CLI (explicitly prohibited).

## 3. Source checkout, revision selection and licensing/provenance

- Official repository: `https://github.com/archimatetool/archi-scripting-plugin` (MIT).
- Checkout and select the pinned revision: `git clone <repo> && git checkout 9d9fe22f203561a7d24732fd90ea8fb71ee0328b` (tag/描述 `v1.12.0-5-g9d9fe22`).
- Verify licensing (MIT), provenance (official archimatetool org/repo), and available integrity info before building.
- Do not substitute third-party distributions, unofficial forks, or unverified binaries. The premium donor-only module is excluded.
- Do not investigate/install/invoke the NLDD Archi CLI.

## 4. Build and packaging (verified procedure)

Build once (CWD-independent), producing two OSGi bundles, then install to per-user dropins. Key learned facts (the verified `scripts/build-jarchi.sh`):

- Main bundle must be a **JAR** (drop `Eclipse-BundleShape: dir`); use `jar cfm` with real OSGi manifests (not directory bundles).
- Commandline bundle needs `Bundle-ClassPath: .,commons-cli.jar` — the `.` is the jar root; without it the provider class is unfindable ("Unknown identifier").
- Copy NLS `messages.properties` into BOTH jars or you get `NLS missing message` errors.
- Bundle commons-cli (Apache-2.0) into the commandline jar.
- Exclude the premium donor-only module.

Build commands (illustrative; the script is authoritative):
```bash
# from the pinned source checkout
./build-jarchi.sh <repo> <stage>
# produces stage/com.archimatetool.script.jar and stage/com.archimatetool.script.commandline.jar
cp stage/*.jar ~/.archi/dropins/
```
Ensure `~/Documents/Archi/scripts` exists (CommonJS root) before scripting.

## 5. Plugin installation, discovery and configuration

- Install the two jars into `~/.archi/dropins` (back up the directory first; it was empty in this environment).
- `script.runScript` registers in `--help` after installation; run headless via `xvfb-run -a` with `DISPLAY` unset.
- Do not modify `/opt/archi/Archi` or `Archi.ini`.
- Existing architecture models, user config and credentials are protected; bootstrap never overwrites them without approval.

## 6. Headless execution (Xvfb) and process lifecycle

```bash
xvfb-run -a /opt/archi/Archi -application com.archimatetool.commandline.app -consoleLog -nosplash [options...]
```
All 10 native providers and the jArchi `script.runScript` provider require a display on Linux (SWT/GTK); without `DISPLAY` they fail with `SWTError: No more handles [gtk_init_check() failed]`. Use `xvfb-run -a`. Long suites (>~600s foreground) run as tracked background processes with notification; clean up with exact process names (`pgrep -x Archi`) or known PIDs — never `pgrep -f`/`pkill -f` patterns that match your own command line (they self-terminate the session).

## 7. Build reproducibility (functional vs byte-identical)

- **Functionally reproducible:** same version/behaviour; the full suite passes (native 33/33, jArchi 11/11, inspect_models 14/14, combined 58/58 per run and 116/116 clean 2/2).
- **NOT byte-identical:** jar SHA-256 varies by embedded timestamps (observed: main `f9b7ee74…` / `dc9ee17b…`, commandline stable per build but regenerated). Do not claim byte-identical reproducibility unless demonstrated.
- A later assessment verified Archi 5.12.1 + rebuilt jArchi 1.12.0 with native 33/33, jArchi 11/11, inspect_models 14/14 (twice clean) and a read-only reopen of the authoritative model; the 5.8.0 pinned bootstrap remains valid for the system install.
- Record: Archi version/provenance, full jArchi commit SHA, dependency versions, build commands, build environment, produced artifact checksums, install paths, verification results.

## 8. Verification results and status matrix

Practically verified (prior execution, clean 2/2, exit 0):
- Native CLI regression: **33/33 PASS**.
- jArchi capability suite: **11/11 PASS** (T01–T11).
- Combined `verify-all.sh` (build once + 2 clean passes): **116 passed, 0 failed** (58/run × 2 clean runs), ACCEPTANCE: PASS, exit 0, in both clean runs.
- Clean no-build twice-run: RUN 1 ALL PASS, RUN 2 ALL PASS, `overall_fail=0`.

Status matrix:

| Item | Documented | Implemented | Practically verified | Unverified | Blocked |
|---|---|---|---|---|---|
| Official Archi 5.8.0 present + headless | Yes | Yes | Yes (this env) | — | — |
| Archi 5.12.1 at /opt/archi (in place) + rebuilt jArchi 1.12.0 | Yes | Yes | Yes (33/33 native, 11/11 jArchi, 14/14 inspect; model reopen) | — | — |
| System /opt/archi 5.8.0 rollback preservation | — | Yes (preserved package) | — | — | 5.8.0 tree/dropins preserved as rollback; upgrade done in place to 5.12.1 |
| jArchi 1.12.0 built from pinned source + installed | Yes | Yes (`build-jarchi.sh`) | Yes (dropins, script.runScript registers) | — | — |
| Clean-environment INSTALLATION reproduction from a genuinely clean env | — | — | — | **Yes (not demonstrated)** | Clean install needs an isolated env/approval; the working install is preserved (not overwritten to simulate clean) |
| New bootstrap scripts (`check-prerequisites.sh`, `install-archi.sh`, `install-jarchi.sh`, `bootstrap.sh`) | Yes (contract) | **Yes (written from verified procedure)** | **No (not independently executed in this review)** | Yes (execution) | Execution blocked by tool constraints in this review |
| Byte-identical build reproducibility | — | — | — | **Yes (not claimed)** | — |

## 9. Known operational limitations and mitigations

| Limitation (jArchi 1.12.0 / CLI) | Operational consequence | Verified mitigation |
|---|---|---|
| 3-arg `createElement(type,name,folder)` does not relocate (lands at root) | Folder placement via that form fails | Use `FolderProxy.createFolder`/folder preservation; document as a gap |
| `children("connection")` and connection `.relationship` return 0/none | Connections persist but are not queryable that way | Use `children()` total or Open Exchange XML `sourceConnection` |
| `delete(false/true)` is diagram-object-only (keep-children) | Misuse leaves diagram objects | Use 0-arg `delete()` for full cascade (element + relationships) |
| CLI exit `0` even when a script throws / provider fails | Exit code alone is unreliable | Detect via `-consoleLog` output, success markers, artifact existence/content, persistence, postconditions |
| Build not byte-identical (timestamps) | Jar hashes differ between builds | Accept functional reproducibility; do not claim byte-identical |
| Throwing jArchi script + later `--saveModel` can persist partial changes | A non-zero/throwing script does not prove no mutation | Use `--abortOnException`, split verified batches, assert saved counts/content; verify the artifact |
| `createArchimateView(name)` leaves the native Viewpoint unset | Views can be created with no viewpoint | Use `view.setViewpoint(id)`, save, reopen, verify the XML `viewpoint` attribute; selection is `archimate`, assignment/verification is `archi` |
| Markdown/HTML documentation rendering is 5.10+; 5.8.0 shows raw syntax | An older toolchain can appear to lose formatting | Version-gate the capability; test with an isolated model and HTML report; the model stores plain text |

These limitations do not block the mandatory capabilities (CRUD, navigation, persistence, views, folders, deterministic failure, no-mutation, idempotency all verified).

## 10. Boundaries and non-goals

- Native ArchiMate model = authoritative Single Source of Truth; jArchi = technical extension (not a separate authority); Open Exchange XML = standards interchange; ArchiMate semantic validation = `archimate` skill (successful jArchi ops do not establish semantic correctness).
- No paid subscriptions/donations/purchases; no NLDD Archi CLI; no system-wide configuration changes or extra infrastructure/containers/VMs without explicit approval; no modification of existing production architecture models.
- Do not silently lower acceptance criteria; do not modify unrelated skills or implement additional validation frameworks.
- Prerequisite approval: one Clarify request for the complete known plan; a declined/unanswered/timed-out Clarify never authorizes installation; if all prerequisites are satisfied, no unnecessary approval/reinstall.

## 11. Isolated upgrade to 5.12.1 (later assessment)

The later assessment upgraded `/opt/archi` to Archi 5.12.1 (build `202612081119`) in place (the earlier isolated tree remains available for rollback) and rebuilt jArchi 1.12.0 from the same pinned source against the new platform. Verified results: native 33/33, jArchi 11/11, inspect_models 14/14, twice clean; the authoritative model reopened read-only with counts preserved and its SHA-256 unchanged. The 5.12.1 tree is the active system installation; the 5.8.0 tree/dropins are preserved as the rollback package. Rollback = restore the backed-up 5.8.0 tree/dropins and remove the 5.12.1 dropins/areas. Exact commands, checksums, isolated areas, and the root-owned system path constraint are in the assessment evidence; the operational rule is: verify before changing, isolate when system paths are unapproved, rebuild jArchi for the new platform, verify with scratch copies, and restore on failure.
