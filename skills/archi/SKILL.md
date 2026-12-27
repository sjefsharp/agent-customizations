---
name: archi
description: "Archi CLI + jArchi: invocation, bootstrap, verification."
version: 1.2.1
author: Hermes Agent (architect profile)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [archi, archimate, cli, command-line, verification]
---

# Archi Native CLI — Skill

> **Active Omarchy baseline (2026-12-26):** pacman owns Archi **5.12.1-1** (build `202612081119`) at `/opt/archi/Archi` and `/usr/share/applications/archi.desktop`. jArchi **1.12.0** uses the verified pair in `~/.archi/dropins`. The CLI application ID and invocation path are unchanged. `scripts/check-prerequisites.sh` targets this release; serialize it with the shared Archi lock because provider help can refresh runtime caches. The 5.8.0-specific suite and install/build recipes below are historical verification and rollback references, not instructions to reinstall 5.8.0 or tests to claim a current-release pass. Use the issue 1 producer evidence for the targeted 5.12.1 smoke scope. Do not equate the tool upgrade with an ArchiMate language change.

## Table of contents

- [1. Product identity — read first](#1-product-identity--read-first)
- [2. Verified native invocation](#2-verified-native-invocation)
- [3. Common options](#3-common-options)
- [4. Capability inventory — 10 native providers](#4-capability-inventory--10-native-providers)
- [5. Operational patterns and examples](#5-operational-patterns-and-examples)
- [6. Error handling, exit codes and logging](#6-error-handling-exit-codes-and-logging)
- [7. Capability limitations and gaps](#7-capability-limitations-and-gaps)
- [7a. Standards-based Open Exchange XML round-trip](#7a-standards-based-open-exchange-xml-round-trip)
- [7b. Capability attribution & verification discipline](#7b-capability-attribution--verification-discipline)
- [8. Version and environment compatibility](#8-version-and-environment-compatibility)
- [9. Executable verification suite](#9-executable-verification-suite)
- [9a. jArchi extension — built from source, installed, practically verified](#9a-jarchi-extension--built-from-source-installed-practically-verified)
- [9b. Verification-harness workflow](#9b-verification-harness-workflow)
- [9c. Deterministic prerequisite bootstrap — learn once, execute deterministically](#9c-deterministic-prerequisite-bootstrap--learn-once-execute-deterministically)
- [9d. Version updates, isolated verification and version-pinned skills](#9d-version-updates-isolated-verification-and-version-pinned-skills)
- [9e. Effective configuration and migration readiness](#9e-effective-configuration-and-migration-readiness)
- [Shell-script gates (before executing any script)](#shell-script-gates-before-executing-any-script)
- [10. Authoritative sources](#10-authoritative-sources)
- [11. SKILL.md frontmatter conformance — open spec vs Hermes extensions](#11-skillmd-frontmatter-conformance--open-spec-vs-hermes-extensions)

## When to Use

Use this skill when operating the official Archi CLI headless or via the jArchi extension, building/installing jArchi from pinned source, or maintaining the verification suites. For installation/bootstrap provenance and the honest verified/unverified/blocked status, see `references/installation.md`; for jArchi source-based capabilities and the practical-verification matrix, see `references/jarchi.md`.

**Load order (progressive disclosure):** start here; per-provider syntax/evidence → `references/providers.md`; install paths, pinned versions, checksums, status honesty and build/verify provenance → `references/installation.md`; jArchi capability matrix/gaps → `references/jarchi.md`; fit-gap vs the original acceptance criteria → `references/fit-gap.md`; authoritative sources → `references/sources.md`.

## 1. Product identity — read first

**Archi means the official ArchiMate modeling application from archimatetool** (https://www.archimatetool.com/). Everything in this skill concerns that product only.

Verified facts about the installation on this machine:

| Fact | Verified value | How established |
|---|---|---|
| Executable | `/opt/archi/Archi` (ELF 64-bit Eclipse RCP launcher) | `ls -l`, `file` |
| Native CLI application id | `com.archimatetool.commandline.app` | `--help` prints it and registers providers under it |
| Installed system version | **5.12.1** (build `202612081119`) | Installed plugin/feature versions, e.g. `com.archimatetool.commandline_5.12.1.202612081119.jar`; the CLI has no `--version` option |
| Previous rollback version | **5.8.0** (build `202602181035`) | Preserved as rollback package; not the active default. Verify before assuming any script pins it. |
| Bundled JRE | `/opt/archi/jre`, Temurin 21.0.x | `-Dosgi.requiredJavaVersion=21` in `Archi.ini` |
| Configuration | `Archi.ini` (do not modify) | read |

Never invoke the lowercase `archi` command through PATH. On this machine `type -a archi` → `archi: not found`; it is not installed. If present elsewhere it denotes the NLDD CLI, which is a different product and is explicitly out of scope. All commands in this skill use the absolute path `/opt/archi/Archi`.

**Version is an assumption, not a capability fact.** The active system install is 5.12.1-1; some shipped bootstrap/install scripts may still pin 5.8.0 from the previous default. Verify the executable and version before relying on any command; when the toolchain changes, test through scratch copies and report the version-pin gap. Do not modify authoritative skills or models during an assessment, and do not assume a documented version is the installed one.

Do not modify `/opt/archi/Archi` or `Archi.ini`.

## 2. Verified native invocation

The contract verified at runtime:

```bash
/opt/archi/Archi \
  -application com.archimatetool.commandline.app \
  -consoleLog \
  -nosplash \
  [options...]
```

- `--help` works without an X display. **All providers require a display on Linux** (SWT/GTK): without `DISPLAY` they fail with `org.eclipse.swt.SWTError: No more handles [gtk_init_check() failed]`. Provide a virtual display with `xvfb-run -a` (verified) or `export DISPLAY=:0.0` when an X server is available.
- `Archi.ini` fixes `-cleanConfig`, `-nl en`, data location `~/Documents/Archi`, instance area `~/.archi`. Do not edit it.
- Providers execute **by priority, not by command-line position**: load/create (10) → import (20) → run script (30 — not installed) → export/report (40) → save (50). When the same option is repeated, the **first occurrence wins** (verified for `--saveModel`).
- The "current model" flows between providers in a single invocation.
- **Headless invocation contract (verified with `xvfb-run -a`):**
```bash
xvfb-run -a /opt/archi/Archi \
  -application com.archimatetool.commandline.app \
  -consoleLog -nosplash \
  [options...]
```

## 3. Common options

| Option | Meaning | Verified behaviour |
|---|---|---|
| -a, --abortOnException | Stop remaining providers when one throws (intended) | Not reliable in this headless build: it HANGS on exceptions (>300s observed) instead of exiting non-zero; do not use it for T10/abort automation. T10 omits it and uses the absent save + exception output; the guard rejects timeouts/signals. |
- `-h, --help` | Show usage, registered providers and options | Verified: exit `0`, works without a display **but does not list every registered capability** — jArchi's `script.runScript` provider is functional yet absent from `--help`. Do not conclude a capability is missing from `--help` alone; verify by actual invocation with `--loadModel/--script.runScript/--saveModel` (jArchi extension, section 9a) |
| `-p, --pause` | Keep console open until RETURN is pressed | Blocks automation; do not use in scripts |

## 4. Capability inventory — 10 native providers

All 10 providers registered by the installed CLI were discovered via `--help` and **each was practically verified** (see `scripts/verify-archi-cli.sh` and references/providers.md).

| # | Provider | CLI option | Status |
|---|---|---|---|
| 1 | Create Empty Model | `--createEmptyModel [*.architemplate file]` | Verified |
| 2 | Load Model | `--loadModel <*.archimate file>` | Verified |
| 3 | Save Model | `--saveModel <*.archimate file>` | Verified |
| 4 | Import an Archi Model | `--importModel <*.archimate file>` (+ `.update`, `.updateAll`) | Verified |
| 5 | Import from CSV | `--csv.import <csv file/dir>` | Verified |
| 6 | Import from Open Exchange XML | `--xmlexchange.import <*.xml file>` | Verified |
| 7 | Export to CSV | `--csv.export <path>` (+ `csv.*` options) | Verified |
| 8 | Export to Open Exchange XML | `--xmlexchange.export <path>` (+ `xmlexchange.*` options) | Verified |
| 9 | HTML Reports | `--html.createReport <path>` | Verified |
| 10 | Jasper Reports | `--jasper.createReport <path>` (+ `jasper.*` options) | Verified |

**Not installed in the native CLI (documented in the official wiki but absent from this installation's `--help`):** Load & Clone Collaboration Model (`modelrepository.*` options). **Run an Archi Script File (`script.runScript`) is NOT a native CLI provider either** — but it IS available through the jArchi extension (built from source and installed, see section 9a), which registers that provider. Treat the native CLI alone as having no scripting provider; use jArchi (section 9a) for scripting.

## 5. Operational patterns and examples

All examples use the headless-verified invocation `xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash [options...]` (no X server required). These headless invocations access the shared `~/.archi` OSGi config and instance areas and therefore must be serialized with the flock mechanism described below before execution.

> **Operational execution contract — serialize shared `~/.archi` (OSGi config + instance areas).** Every agent-initiated Archi or jArchi operation that touches the shared `~/.archi` area must run under the same exclusive-flock serialization used by the verification suites (shared lockfile `/tmp/archi-cli.lock`, overridable via `ARCHI_LOCK`): bounded acquisition (60s → explicit `LOCK_TIMEOUT`), bounded execution (jArchi 180s / native 120s → explicit timeout error), explicit failure reporting, no retry, no per-invocation `-Dosgi` area isolation, serialize rather than parallel. The `verify-*.sh` wrappers (`jrun`/`run_cli`/`run_direct`) already apply this to their entry points; agents running Archi/jArchi directly — including the examples below — must apply the same serialization (flock wrapper or equivalent exclusive lock) and must NOT invoke headless Archi/jArchi raw or concurrently.

Create an empty model:
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --createEmptyModel --saveModel m.archivate
```

Create from the bundled template:
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash \
  --createEmptyModel /opt/archi/plugins/com.archimatetool.templates_5.8.0.202602181035/templates/customizable-report.architemplate \
  --saveModel m.archivate
```

Load a model and export CSV (writes `out/elements.csv`, `out/properties.csv`, `out/relations.csv`):
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --loadModel base.archivate --csv.export out
```

Load and export Open Exchange XML (schema-validated on export):
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --loadModel base.archivate --xmlexchange.export out.xml
```

XML round trip (import into a fresh model):
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --createEmptyModel --xmlexchange.import out.xml --saveModel rt.archivate
```

Import an Archi model (replace), with update variants:
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --createEmptyModel --importModel base.archivate --saveModel copy.archivate
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --loadModel base.archivate --importModel base.archivate --importModel.update --saveModel merged.archivate
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --createEmptyModel --importModel base.archivate --importModel.updateAll --saveModel ua.archivate
```

HTML report (includes rendered view diagrams as images):
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --loadModel base.archivate --html.createReport report
```

Jasper report (PDF is default; output file is `<filename>.pdf`):
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --createEmptyModel --jasper.createReport j --jasper.title "Report" --jasper.filename r
# HTML with explicit locale
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --loadModel base.archivate --jasper.createReport j --jasper.title "Report" --jasper.filename r --jasper.format HTML --jasper.locale en_GB
```

Single-invocation pipeline (providers reorder by priority; save happens last):
```
xvfb-run -a $ARCHI -application $APP -consoleLog -nosplash --loadModel base.archivate --csv.export p --xmlexchange.export x.xml --html.createReport h --saveModel final.archivate
```

## 6. Error handling, exit codes and logging

- **Exit codes are unreliable.** Exit `0` means success, but it is *also* returned for many failures: missing input file, invalid model XML, and unrecognised options (silently ignored). Always check console output (`-consoleLog`) **and** the produced artifacts.
- `-a/--abortOnException`: intended to stop later providers, but in this headless build it HANGS on exceptions (>300s observed) rather than exiting non-zero; a `124` there is a timeout, not a genuine abort. Do not use it for T10/abort automation; use the absent save + exception output and reject 124/125-127/>=128. Exit codes remain unreliable.
- Missing input file (`--loadModel` of an absent file): silent, no `Loaded model` line, exit `0`, nothing saved downstream.
- Invalid model file: `SAXParseException` / `Could not load model` in output, exit `0`, no current model for subsequent providers.
- `--pause` blocks forever waiting for RETURN — never use it in automation.
- CSV import semantics (verified): it reconciles by element ID onto an existing model; importing CSV into an empty model persisted nothing. CSV import cannot create new model content.

## 7. Capability limitations and gaps

| Capability | CLI support | Basis |
|---|---|---|
| Load / save a model | Yes | Providers 2, 3 verified |
| Create model from empty/template | Yes | Provider 1 verified |
| Import model / CSV / Open Exchange XML | Yes | Providers 4–6 verified (import is ID-based reconciliation) |
| Export CSV / Open Exchange XML / HTML / Jasper | Yes | Providers 7–10 verified |
| Create new elements / relationships / views | **Yes, via standards-based XML import** | `--importModel` and `--xmlexchange.import` create new ids (verified: fixture + 2 elements + 1 relationship + 1 view) |
| Manage element properties/documentation | Via import | XML and CSV carry documentation and user properties; no direct CLI setter |
| Create/modify views or diagrams | **Yes, via standards-based XML import** | Views are created on import (verified); view images only via HTML/Jasper reports |
| Validate model integrity or ArchiMate semantics | **No** | No validation provider; XML exchange validates its own XSD only |
| Human-readable documentation export | **Yes** | HTML reports, Jasper reports verified |
| Machine-readable data export | **Yes** | CSV, Open Exchange XML verified |
| Collaboration / Git model clone | **No** | Documented in wiki, provider not installed |
| Archi scripting (native CLI) | **No** | Not a native CLI provider; available via the jArchi extension (section 9a) |
| `--version` | **No** | Not a supported option; version read from installed plugins |
| Headless without an X display | **Yes (via `xvfb-run -a`)** | SWT/GTK requires a virtual display; `xvfb-run -a /opt/archi/Archi ...` works (verified: create, save, CSV/XML export, XML import round-trip, HTML report all pass headless) |

Exit codes are unreliable — see section 6 for the full rule; under headless `xvfb-run -a`, abort-on-exception hangs rather than exiting `124` (treat `124` as a timeout/failure), and failing schema validation still leaves an empty artifact. Always detect failure through `-consoleLog` output **and** produced artifacts, never exit code alone.

**Schema validation vs ArchiMate semantic validation (verified distinction):**
- Schema validation (XSD + referential identity constraints): **enforced** — export prints `Validating... Validated!`; a relationship whose target id does not exist is rejected with `cvc-identity-constraint.4.3`.
- ArchiMate semantic validation: **not performed** — a schema-valid but semantically questionable relationship (e.g. a `Serving` relationship between incompatible ArchiMate types) is imported without complaint. Semantic correctness remains the responsibility of the `archimate` skill (relationship tables, derivation rules, restrictions).

## 7a. Standards-based Open Exchange XML round-trip

The Open Group ArchiMate Exchange File Format (Open Exchange XML) is the standards-based mechanism for exchanging ArchiMate models between tools. It is **not** a persistent format; it conveys instance data (elements, relationships, diagrammatic information) that an ArchiMate-aware tool re-imports into its native format.

Verified round-trip behaviour (Archi 5.8.0, self-contained fixture via `scripts/make-fixture.py`, 11 elements / 6 relationships / 2 views / 4 folders):

| Round-trip aspect | Result | Evidence |
|---|---|---|
| Model identity (name + model id) | Preserved | `name="Controlled Test Model"`, `id="id-test-model"` identical before/after |
| Model elements | Preserved (11 → 11) | Identical `xsi:type` distribution |
| Model relationships | Preserved (6 → 6) | `source`/`target` direction preserved (e.g. `id-r-influence`: `id-e-customer` → `id-e-goal`) |
| Views / diagrams | Preserved (2 → 2) | `ArchimateDiagramModel` count identical; diagram objects and connections identical |
| Element documentation | Preserved | `<documentation>` count identical |
| Element properties | Preserved | `<property>` count identical |
| Folder structure | **Not identity-preserved** | Archi regroups into standard ArchiMate layer folders with regenerated IDs |
| XSD schema validation | Export validated | Export prints `Validating... Validated!`; `xsi:schemaLocation` references Open Group `archimate3_Diagram.xsd` |

Caveat: successful XML import establishes **syntactic** validity (XSD) only, not ArchiMate semantic correctness. Semantic validation remains the responsibility of the `archimate` skill (relationship tables, derivation rules, restrictions).

## 7b. Capability attribution & verification discipline

When answering "what can this tooling/skill actually do," enumerate the capability layers and attribute each capability to its true owner:

- **Native CLI providers** (the 10 in §4) — what the stock CLI can do headless.
- **Installed extensions/plugins** (e.g. jArchi registering `script.runScript`) — capabilities the CLI alone lacks (element/relationship CRUD, navigation, view creation). Credit these to the extension, not the CLI.
- **Semantic/derivation validation** — the `archimate` skill's deterministic domain. No CLI provider and no jArchi operation is a validator: jArchi/edit operations do not establish ArchiMate semantic correctness, and a schema-valid import is not a semantically correct model.

Pitfalls:
- **Absence claims need a recursive, evidence-based check.** Search the whole skills tree (skills may live in nested category subdirectories, e.g. `skills/<category>/<skill>/`, not only top-level `skills/<skill>/`) and check installed dropins/plugins/contracts before concluding "not installed" or "no capability." A flat top-level search can produce a false "not installed."
- **Keep verification-status distinctions distinct when reporting:** an exchange/XSD schema version is not a model-language version; count-preservation is not content-losslessness; and a passing test suite is a representative subset, not full normative coverage. (Full treatment is in the `archimate` skill; `archi`'s §7a round-trip and §9 suites only establish persistence/import/edit success.)
- **Standing rule:** cross-skill capability assumptions rest on current installed skill contracts and verification evidence, not historical session context or memory. (The full cross-skill rule is recorded in the `archimate` skill; do not re-derive it per session.)
- **`inspect_models.py` parses native `.archimate` by local tag names and reads `<sourceConnection>` nested inside each `<child>` (DiagramObject), so it reports populated view objects/connections and detects dangling relationships/elements, direction mismatches and missing bounds via `--check`. This was a historical defect: namespace filtering, or a direct-child-only connection lookup, reports 0 objects/connections for every populated view. `scripts/verify_inspect_models.py` (14 production checks) guards the fixed behavior; a future edit that reintroduces namespace filtering or direct-child-only connections fails it. Element/relationship counts and identities remain reliable; semantic viewpoint appropriateness remains the `archimate` skill's responsibility. (Why: the root declares an `archimate` namespace prefix, but child elements are unprefixed and connections are nested, not direct children; the type lives in xsi:type.)

## 8. Version and environment compatibility

- Application: Archi 5.12.1-1 (build `202612081119`), Eclipse RCP, GTK3 on Linux.
- Java: bundled JRE 21.0.x at `/opt/archi/jre` (required: 21). System Java 27 is present but the launcher uses the bundled JRE.
- Locale: `Archi.ini` sets `-nl en`; Jasper reports accept `--jasper.locale` (e.g. `en_GB`, default = system locale).
- Behaviour verified on this Omarchy Linux host with X server `:0`; elsewhere a virtual display (Xvfb) may be needed per the official headless documentation.

**Determining the installed Archi's ArchiMate *exchange* schema vs *language* version (diagnostic):** there is no `--version` for the spec. Inspecting the `xsi:schemaLocation` of an Open Exchange export (`--xmlexchange.export`) tells you which **exchange-format** schema Archi emits — Archi 5.12.1 exports against the ArchiMate 3.2 exchange schema (`http://www.opengroup.org/xsd/archimate/3.2/archimate3_Diagram.xsd`). That is **exchange-format evidence, not proof of the ArchiMate language/metamodel version**: an exchange/XSD schema does not establish which language version an application supports, and Archi's internal `.archimate` `version="5.0.0"` is its own model-format version, not the ArchiMate spec version. **Archi 5.12.1 supports ArchiMate 3.2** per the official download page (archimatetool.com/download). Do not use the exchange schema to "choose the normative specification baseline" — the normative baseline is chosen by authoritative reference material (e.g., the ArchiMate 3.2 specification C226) and is recorded in the `archimate` skill. The bundled `org.opengroup.archimate.xmlexchange_*` jar carries the `archimate3_*` (3.x family) exchange schemas.

## 9. Executable verification suite

`scripts/verify-archi-cli.sh` runs the complete native capability verification:

```bash
./scripts/verify-archi-cli.sh
```

It is self-contained: it generates a controlled fixture model via `scripts/make-fixture.py` (no dependency on any pre-existing project model), creates disposable workspaces under `mktemp -d`, runs every provider headless through `xvfb-run -a` with `DISPLAY` unset (no desktop display required), and asserts expected vs actual behaviour. It writes machine-readable results to a timestamped results directory (`results/summary.json` + `results/tests/*.json`) and exits non-zero if any assertion fails. The suite covers 33 checks: executable identity, installed version, help, all 10 providers, CSV/XML/HTML/Jasper export and import, round-trip fidelity, XML-import creation of new elements/relationships/views, schema vs semantic validation, XSD referential integrity, deterministic failure detection, provider priority ordering, and headless execution.

Run it twice from equivalent clean initial states (the script creates a fresh workspace each run) to confirm reproducibility.

## 9a. jArchi extension — built from source, installed, practically verified

jArchi (the official Archi scripting plug-in, github.com/archimatetool/archi-scripting-plugin, v1.12, MIT licence) is an **extension of the official Archi toolchain, not a separate authority**. It is built from the pinned upstream source and installed into the per-user dropins, registering the native `script.runScript` provider that the stock Archi CLI does not ship. The native ArchiMate model remains the Single Source of Truth; jArchi is used for direct technical model operations, and Open Exchange XML remains the standards-based interchange. ArchiMate semantic validation stays with the `archimate` skill — successful jArchi operations do not establish semantic correctness.

Build & install (no new system dependencies; javac + the 208 Archi platform JARs + bundled GraalJS; commons-cli bundled, Apache-2.0; no paid anything):
- `scripts/build-jarchi.sh <repo> <stage>` compiles the two bundles (main with GraalJS engine; commandline `script.runScript` provider) and assembles OSGi jars. Install: copy the two jars to `~/.archi/dropins`. Build tooling and its `deps/commons-cli-1.5.0.jar` dependency ship with the skill.
- Practical build facts (learned the hard way): the main bundle must be a JAR (drop `Eclipse-BundleShape: dir`); the commandline bundle needs `Bundle-ClassPath: .,commons-cli.jar` (the `.` is the jar root — without it the provider class is unfindable); NLS `messages.properties` resources must be copied into the jars or you get `NLS missing message` errors; jArchi 1.12 needs the CommonJS root `~/Documents/Archi/scripts` to exist or scripts fail with "Invalid CommonJS root folder".

Verified by `scripts/verify-jarchi-cli.sh` (T01–T11, all pass) and the combined `scripts/verify-all.sh` (native 33/33 + jArchi 11/11 + inspect_models 14/14, twice from clean states). Key verified capabilities and quirks (full matrix in `references/jarchi.md`):
- `delete()` on a model element/relationship takes **0 args and CASCADE** to its relationships (deleting an element removes its relationships); the `delete(boolean)` form is diagram-object-only (keep-children).
- Navigation is on the **Collection**: `$(element).inRels()/outRels()/rels()` (no selector argument on the element proxy); `rel.source()/rel.target()` for endpoints.
- `view.add(rel, srcObj, tgtObj)` creates and persists a diagram connection, but the `children("connection")` type-filter and the connection `.relationship` accessor return 0/none in 1.12.0 (use `children()` total or the Open Exchange XML `sourceConnection`).
- Documented **gap**: 3-arg `createElement(type, name, folder)` creates the element but does NOT relocate it into the folder (lands at root); folder PRESERVATION and subfolder creation (`FolderProxy.createFolder`) work.
- **Deterministic failure:** an invalid relationship direction (e.g. assignment-relationship role→actor) is rejected (catchable via try/catch) and NOT persisted. The Archi CLI exit code is `0` even when a script throws — detect via output/model, not exit code.
- **A throwing script followed by `--saveModel` can persist partial changes.** A script exception does not automatically roll back changes made by earlier operations, and a later save provider can write them. `--abortOnException` is intended to stop later providers, but it hangs on exceptions in this headless build (>300s), so do not rely on it in automation; split realizations into small verified batches, and assert the saved model's counts/content; never infer 'nothing changed' from a nonzero exit or from the script throwing. Verify the artifact, not the process.
- **View viewpoints are not set by `createArchimateView(name)`.** The one-argument creator leaves the native Viewpoint unset (the original model's four views were all `viewpoint=None`). Set it explicitly with `view.setViewpoint('motivation' | 'stakeholder' | 'goal_realization' | 'requirements_realization')`, save, reopen, and verify the XML `viewpoint` attribute and content counts. `view.attr('viewpoint')` is not exposed (`Unknown identifier: attr`); use `setViewpoint`/`getViewpoint`. A missing viewpoint is a representation gap; viewpoint selection is the `archimate` skill's responsibility, native assignment/verification is `archi`.
- **Documentation rendering is version-gated.** Archi 5.10+ renders Markdown/HTML in the Properties tab and HTML reports; 5.12.1 renders, 5.8.0 shows raw syntax. The native model stores plain text (HTML escaped in XML), not converted HTML. Verify with an isolated model and an HTML report; do not attribute 5.10+ rendering to older versions, and do not assume reports are the only renderer.
- **jArchi manifest `Require-Bundle` version pin.** The installed jArchi `com.archimatetool.script.commandline.jar` manifest declares `Require-Bundle: com.archimatetool.commandline;bundle-version="5.8.0"` even though it operates against Archi 5.12.1. OSGi may still resolve it depending on version-range semantics; do not interpret the manifest pin as incompatibility. Verify by actual `script.runScript` registration via `--help` after any toolchain change.
- **Built-in vs custom properties.** `name`, `documentation`, `id`, `bounds`, and `viewpoint` are built-in attributes; `manifestId`, `status`, `traceability`, and `rationale` are custom properties. Inventory them per object (elements, relationships, views, folders); jArchi may not expose folder/view property creation. External Markdown frontmatter can duplicate custom metadata — treat the native model as authoritative and track synchronization risk. Verify persistence by re-parsing and matching `manifestId`, not internal IDs.
- **A read-only script + `--saveModel` leaves the model unchanged (no unintended mutation); re-setting a property to a constant is idempotent (count stable).
- **`--script.runScript` requires a `.ajs` file with an absolute path.** A relative `.js` path is rejected with `Script Provider not found for file`. Always pass `.ajs` + absolute path (e.g. `--script.runScript /abs/path/realize.ajs`). Ensure `~/Documents/Archi/scripts` exists — jArchi's CommonJS root must exist or scripts fail with `Invalid CommonJS root folder`.
- **Canonical identity via `manifestId` property.** jArchi auto-generates internal `id-xxx` IDs that are not stable across realizations. Preserve canonical element/relationship identity by writing a `manifestId` property on every created element and relationship, and verify persisted content by re-parsing the model and matching on `manifestId` rather than the internal ID.
- **Read-only reopen verification.** To prove a saved model can be reopened and verified, run a read-only jArchi script (`--loadModel` + `--script.runScript`, no `--saveModel`) that asserts element/relationship/view counts and that every expected `manifestId` is present.
- **HTML report `IGNORE_ERROR_*` warnings are cosmetic.** `--html.createReport` emits benign `no such template: /IGNORE_ERROR_<property>` warnings for custom element/relationship properties; the report still generates correctly with rendered view images. Not a defect.

## 9b. Verification-harness workflow

Run the suites so results reflect the suite, not the harness:
- **Build once, isolated and non-destructive.** `verify-all.sh` exports a per-run HOME under `$BASE/home` (Archi.ini resolves dropins to `%user.home%/.archi/dropins`), builds into `$BASE/stage`, installs the two bundles into `$HOME/.archi/dropins` under that isolated HOME, and runs native 33 + jArchi 11 + inspect_models 14 twice from clean fixtures. It never writes the active `~/.archi/dropins`; assert the real jar hashes before/after. Create `$HOME/Documents/Archi/scripts` under the isolated HOME too — without that CommonJS root, T10 can time out (exit 124) and the guard correctly rejects the setup gap. Prove each gate with a synthetic failure (`references/verification-safety.md`); a happy-path run alone is not proof. It clones a fresh pinned `9d9fe22f203561a7d24732fd90ea8fb71ee0328b` build repo under `$BASE/build.XXXXXX` and resets only that temp clone; any `$BASE/repo` checkout is preserved untouched (branch/HEAD/untracked files). Build staging must be empty or owned by `build-jarchi.sh` (marker); it never `rm -rf` a supplied non-empty directory. The aggregate enforces exact counts (33/11/14, 58/run, 116/2 runs) and exit 0; 124/125+/timeouts/signals fail.
- **Harness JSON and version records are generated, not hand-written.** `verify-archi-cli.sh` encodes every per-test record and the summary with Python `json.dumps` (`json_string`) and re-parses all records plus the summary, so a quote or backslash cannot emit invalid JSON; it detects the Archi version/build from the installed `com.archimatetool.commandline_*.jar`, accepts that detected version in T2, and discovers the template from the versioned `com.archimatetool.templates_*` directory. Hardcoding 5.8.0 would leave stale records on a 5.12.1 install.
- **Count evidence with an anchored prefix.** A `grep -c '^ \[PASS\]'` pattern expects one leading space while PASS lines begin with two; it reports 0 and the suite still exits 0. Verify the count on a known fixture, anchor to the real prefix (or parse the fixed-width indentation), and treat a suspicious zero as a failure. Same for `FAIL` and `SKIP` counts.
- **Never reset an existing checkout; use a fresh build clone.** `$REPO` may hold a branch, HEAD or untracked work. `verify-all.sh` preserves it and clones a fresh pinned build repo under `$BASE/build.XXXXXX`, resetting only that temp clone. If you refactor this, assert `$REPO`'s branch/HEAD/status and a sentinel after a run; `git checkout --detach` must never target it.
- **T10 must reject timeout/signal exits and the `-a` hang.** `t10_guard` accepts a completed exit 0 or genuine 1/2 only with exception output and no save; it rejects 124 (timeout), 125-127, and >=128. `-a/--abortOnException` hangs on exceptions in this Archi build (>300s), so T10 omits it and relies on the absent save + exception output; the exit code is unreliable under headless. Run `--t10-guard-selftest`; a timeout must never pass.
- **Aggregate acceptance needs exact counts and exit status.** Require 33/11/14 per run, 58/run and 116/2 runs, exit 0, and no timeout/signal; `exit 0` with missing/extra PASS lines is not a pass. Use the count/exit/timeout gates in `verify-all.sh`.
- **Long suites (> the ~600s foreground limit): run `background=true` with notification** — not `nohup`/`disown`/`setsid` (rejected by the harness). To stop orphaned processes use exact process names (`pgrep -x Archi`) or known PIDs; do **not** use `pgrep -f`/`pkill -f` patterns that match your own command line — they self-terminate the session.
- **Build scripts must be CWD-independent:** resolve bundled dependencies/resources via the script's own directory (`SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"`), not `$PWD` — a `$PWD`-relative path breaks when invoked from another directory.
- **Runner paths:** compute `SCRIPTS_DIR` (the `scripts/` dir) and `SKILL` (its parent) separately; don't prefix a scripts dir with `/scripts` (wrong path → exit 127).

### Aggregate-harness failure modes and countermeasures (verified pitfalls)

These failure modes were reproduced against harness stubs and raw CLI invocations; each can turn a real defect into a reported PASS.

- **Validate aggregate inputs fail-closed.** `RUNS` (and any per-suite override) must be a positive integer ≥ 1; reject `0`, `00`, non-numeric, negative, and non-integer values with a usage error and non-zero exit before any suite runs. Never report PASS over zero runs — an empty run is not a pass. (Reproduced: `RUNS=0`/`00`/`000` produced `ACCEPTANCE: PASS — actual 0/0 over 0/0 clean runs`.)
- **Per-invocation isolated artifact paths; never shared `/tmp` log names.** Concurrent runs must not adopt each other's results; write every log/result/cache inside a private `mktemp -d` root per invocation/run, and serialize shared state with an exclusive flock inside that root. A shared fixed path (e.g. `/tmp/native_1.txt`) lets a later instance overwrite an earlier instance's FAIL with a PASS and both instances then report PASS.
- **Capture child exit status directly and immediately.** `filtered=$(cmd | grep ...); rc=${PIPESTATUS[0]}` captures the assignment status (always 0), not the child's. Read `$?` right after the command (or pipe without assignment) so timeout (`124`), usage/launch (`125–127`), and signal (`>=128`) statuses propagate as FAIL/BLOCKED and never as PASS. Dead status branches never fire.
- **`-Duser.home` isolation, not just `export HOME`.** Java resolves `user.home` from the passwd entry, so `export HOME` alone does not isolate Archi/jArchi from the real `~/.archi`. Pass `-Duser.home=<private root>` explicitly for every invocation, plus a private `TMPDIR`/`XDG_CONFIG_HOME`, and verify `~/.archi/dropins` mtime/content is unchanged after a run. `HOME` alone also invalidates clean-profile detection: it reads the real dropins.
- **T10 abort guard requires a compensating assertion.** Accept a completed exit 0 only with exception output, no save, and confirmation later providers did not run; reject `124` (timeout), `125–127`, and `>=128`. Exit code `0` alone never proves an abort occurred — a script exception can still persist partial changes and a later `--saveModel` can write them.
- **Reject symlinked or non-contained staging/result paths.** `realpath`-contain every artifact under the private root; an empty symlinked staging directory can be accepted and written through, escaping containment.
- **Honest statuses: SKIP/UNVERIFIED/BLOCKED never fold into PASS.** Compute the aggregate verdict from per-check statuses only; do not print `ALL TESTS PASSED` or exit 0 when material checks are skipped, unverified, or blocked. A passing count with missing material checks is not a pass.

### Headless verification with shared user state — validate fixtures and assert downstream success

- **Validate the fixture before executing any test.** It must exist, be non-empty, load, and have the expected content (re-read counts). A generation step that silently writes empty/missing files — most often a wrong script path (parent dir vs `scripts/`) — yields `Could not load model` and false failures; check file size and load with the known-good/original path before attributing a failure to tooling/flags.
- **Do not trust a startup/first-line marker alone.** It prints before any model access, so empty-fixture/startup failures pass as false passes. Assert downstream evidence that the model loaded with expected content and no load-error (marker + counts-based expected counts + no `Could not load model`).
- **Serialize shared user state under concurrency.** When headless CLI invocations share a user config/instance area (`~/.archi`, OSGi config/instance), concurrent/leftover processes contend → exit-1 (`Repository already exists`/`profile is currently in use`) or hang (`.cp` zip-open/timeout) → no marker. Serialize deterministically with an exclusive flock on a shared lockfile covering all entry points that share that config, with bounded acquisition (e.g., 60s → explicit `LOCK_TIMEOUT`/non-zero) and bounded execution (e.g., 180/120s → explicit timeout error) and explicit failure reporting. Do not retry, and do NOT use per-invocation OSGi area isolation (it can break model loading → false passes). Parallel execution is not assumed — serialize.
- **Parallel stress-harness pitfall.** With `xargs -P` workers, ensure workers receive required paths/env (export or hardcode) and valid fixtures; missing env in workers → empty model path → all failures misclassified. Verify the fixture is valid (non-empty, loads with the original path) before attributing failures to tooling/flags.
- **Regression scope.** When a change touches only some entry points/capabilities, run targeted regression for the affected capabilities and reuse valid evidence for unaffected ones; do not rebuild the toolchain between verification runs.

## 9c. Deterministic prerequisite bootstrap — learn once, execute deterministically

A future agent starting from a clean supported environment must not repeat this session's research, failed attempts or troubleshooting. Target interaction: one prerequisite check, one Clarify approval (only when changes are needed), one bootstrap invocation, one machine-readable result, then continuation of the architecture task.

- **Prerequisite contract (before any architecture task needing Archi/jArchi):** run `scripts/check-prerequisites.sh` (read-only, no side effects) → identify missing/incompatible/incomplete/non-functional components → reuse a compatible functional install → determine minimum changes → present them through Clarify (ONE request for the complete known plan: components, exact versions/revisions, dependencies, install locations, privileges, config changes, expected costs, risks) → on explicit approval run `scripts/bootstrap.sh` → verify → continue. A declined/unanswered/timed-out Clarify never authorizes installation. If all prerequisites are satisfied, do not request approval and do not reinstall. Do not require jArchi for operations the native CLI can perform correctly.
- **Entry point (`scripts/bootstrap.sh`):** orchestrates only the stages the detected environment requires — detection → dependency install if missing → official Archi retrieval/install → pinned jArchi checkout at `9d9fe22` → compile/package → user-local dropins install → configuration/plugin discovery → Xvfb headless verification → functional verification. Build once; never rebuild between verification runs; never run build and verification concurrently; clean up; an interrupted process must not leave an installation marked complete; preserve failure evidence.
- **Idempotent, non-destructive, secure:** repeated execution against a compatible installation must not download/rebuild/reinstall unnecessarily; existing models, user config, credentials and unrelated files are protected; minimum necessary privileges; verified upstream sources only; no paid items; no NLDD CLI; no system-wide config or production-model changes without approval.
- **Fail-fast, honest exit codes:** do NOT rely on exit code alone — the Archi CLI returns `0` even when a script throws or a provider fails. Detect failure via `-consoleLog` output, explicit script success markers, expected artifact existence/content assertions, model persistence checks and functional postconditions; distinguish timeout / terminated process / application exception / environmental failure / failed assertion; treat `124`, `125`-`127`, and `>=128` as failures unless a test explicitly expects a timeout and asserts the timeout (a timeout is not a successful abort); do not silently retry or improvise.
- **Reproducibility (honest):** functionally reproducible (same version/behaviour, all tests pass) but NOT byte-identical (built jar SHA-256 varies by embedded timestamps) — do not claim byte-identical. Pinned bootstrap: Archi 5.8.0 (rollback package; the active system install is 5.12.1-1); jArchi 1.12.0 source commit `9d9fe22f203561a7d24732fd90ea8fb71ee0328b` (v1.12.0-5). A newer verified build is not automatically required; choose the lowest compatible release for the task. When upgrading, use the isolated workflow in §9d and keep the old installation for rollback. The pinned bootstrap is a reproducible fallback, not a claim that 5.8.0 is the latest stable. Dependencies, build commands, install paths, checksums and the full status table: `references/installation.md`.
- **Known jArchi 1.12.0 limitations (do not silently weaken requirements):** folder placement (3-arg `createElement` no-relocate), connection accessors (`children("connection")`/`.relationship` return 0/none), `delete(false/true)` diagram-only, exit `0` on script throw, and non-byte build — operational consequences and verified mitigations: `references/installation.md` §9 and `references/jarchi.md` §11.
- **Status honesty (this review):** new bootstrap scripts IMPLEMENTED from the verified procedure but NOT independently executed; clean-environment INSTALLATION reproduction UNVERIFIED (working install preserved; not overwritten to simulate clean; isolated env needs approval). Practically verified: the underlying build/install procedure (`build-jarchi.sh` + dropins) and clean VERIFICATION 2/2 (58/run, 116/2 runs, exit 0). Full status matrix: `references/installation.md` §8. A genuine blocker → Clarify, preserve state, report; do not declare completion while mandatory criteria remain unverified.

### 9d. Version updates, isolated verification and version-pinned skills

Order:
1. **Record before changing.** Capture executable paths, versions, build numbers, install method, configuration/dropins, checksums of authoritative models, and a backup/rollback path. No changes until this baseline exists.
2. **Obtain and verify the official release.** Download the published archive and check SHA-256 against the publisher's checksum file; do not trust a mirror's hash alone.
3. **Install isolated when required.** Use a user-local/install-root copy when the system path is root-owned or replacement needs approval. Keep the old installation intact for rollback. A user-local fallback must be documented as such: the system path still points at the old version unless explicitly changed.
4. **Rebuild jArchi against the new platform.** Rebuild from the pinned source against the new Archi platform JARs rather than copying a jar across major versions; verify OSGi compatibility, NLS resources, bundle classpaths, and the CommonJS root. Reinstall into the new isolated dropins/areas.
5. **Verify with scratch copies, not authoritative artifacts.** Run the native/jArchi suites and model reopen checks on patched scratch copies and isolated OSGi areas, serialized with flock. Report which authoritative skill copies were not modified.
6. **Reopen and compare.** Reopen the authoritative model read-only under the new toolchain; compare counts, identities, relationships, views, documentation/properties, and the checksum. Record compatibility and any non-destructive differences.

Pitfalls:
- A root-owned system path cannot be silently replaced; require approval or use the isolated fallback, and state that the old system install remains.
- A newer jArchi is not drop-in compatible by assumption; rebuild and test against the new platform.
- A hardpin in a skill/suite is a test scope, not a capability proof. Patch scratch copies for assessment, but never modify authoritative skills/models to make a test pass.
- If the upgrade fails, stop dependent execution, preserve or restore the old environment, and report; do not silently downgrade or declare success.

This workflow was applied for Archi 5.12.1 + rebuilt jArchi 1.12.0; the exact commands, checksums, isolated areas and rollback paths are in `references/installation.md`.

### 9e. Effective configuration and migration readiness

When a newer tool version is installed or proposed, the question is not only whether it runs, but which executable existing skills and launchers actually use and what is the smallest reliable change that makes the new version the default without stranding rollback.

1. **Inventory effective invocation.** Grep authoritative skills, launchers, bootstrap/CI scripts, and docs for absolute Archi paths, `ARCHI=` assignments, and any `archi` on PATH. Record executable, version/build, and dropins for each entry point. Distinguish installed, documented, and effective paths.
2. **Classify.** Mark each entry point already new, documented-new-but-still-old-effective, or unknown. Do not infer effective configuration from a version number or a user-local install.
3. **Propose the smallest reliable default.** One configurable variable/launcher with the new version default and the old version as explicit fallback; a user-local launcher/wrapper; keep the system install untouched; avoid parallel installs unless required; do not hard-code old paths in new launchers. Require approval before changing skill/launcher/system configuration; skills and authoritative models are off-limits during assessment.
4. **Verify after any authorized change.** Run the actual entry point/smoke, record version/build and artifact counts/checksums, re-run affected suites, and confirm the old path still restores. Verify effective configuration and rollback separately from installation.
5. **Report status separately.** Installed/verified ≠ effective default ≠ migration complete. Never claim migration complete while existing execution paths still use the old version.

Pitfalls:
- A user-local install or a documented newer version does not change what skills/launchers invoke; grep actual callers before declaring the new version default.
- A hard-pin in a suite is a test scope, not a capability proof; patch scratch copies for assessment, never authoritative skills/models, to make a test pass.
- A /tmp wrapper that works is not an installed default; do not present a scratch path as the effective path.
- Migration and rollback are separate claims; verify both the new effective path and the old rollback path, otherwise status is proposed/pending approval.

### Shell-script gates (before executing any script)

- **Syntax-check every shell script before running it.** `bash -n scripts/*.sh` must pass on all `.sh` entry points before any of them is executed — a syntax error (e.g. a mismatched quote in `check-prerequisites.sh`) prevents execution or produces silent wrong results; catch it before you run, not after a failure.
- **Entry-point scripts called directly must be executable (`+x`).** `bootstrap.sh` invokes `check-prerequisites.sh` via `"$CHECK"`; a script without `+x` exits 126 ("Permission denied") when called directly. Verify `+x` on every script an agent or bootstrap invokes directly (entry points only; helper scripts invoked via `bash script.sh` do not need +x).

## 10. Authoritative sources

See `references/sources.md` — official Archi website, command-line interface wiki, source repository, and the Agent Skills specification, with the fact each source establishes for this skill.

Additional skill-local references:

| Reference | Contents |
|---|---|
| `references/providers.md` | Per-provider syntax, semantics, preconditions, failure conditions, evidence for all 10 native providers |
| `references/sources.md` | Authoritative source URLs and what each establishes |
| `references/jarchi.md` | Source-based capability assessment of the official jArchi scripting plug-in (compatibility, installation, licensing, capability matrix, gaps) |
| `references/fit-gap.md` | Architectural fit-gap assessment of CLI+Open Exchange XML, CLI+jArchi, and the combination, against the original operational acceptance criteria |
| `scripts/make-fixture.py` | Self-contained, deterministic fixture-model generator used by the verification suite |
| `scripts/inspect_models.py` | Normalized semantic signature + diff for `.archimate` models (identities, directionality, docs, properties, folders); parses local tags and nested `<sourceConnection>` connections, reports view objects/connections, and `--check` detects dangling refs/direction/bounds (see the §7b fix) |
| `scripts/verify_inspect_models.py` | Production regression for the native inspector: good view with a nested connection, view-before-element order, and corrupted dangling/direction/bounds cases must be detected (14 checks) |
| `scripts/make-extended-fixtures.py` | Extended fixtures used to test standards-based XML import creation and schema-vs-semantic validation |
| `scripts/make-fixture-valid.py` | Integrity-check-passing fixture variant (Goal in a Motivation folder) so jArchi `model.save()` is not blocked by the folder-type violation in the original fixture |
| `scripts/build-jarchi.sh` | Builds the two jArchi OSGi bundles from the pinned official source (MIT) into installable jars; CWD-independent; no new system dependencies; ships with `scripts/deps/commons-cli-1.5.0.jar` |
| `scripts/verify-jarchi-cli.sh` | jArchi functional verification suite (T01–T11): CRUD, deletion cascade, properties/docs, navigation, persistence, folders, views, deterministic failure, no-mutation, idempotency |
| `scripts/verify-all.sh` | Combined runner: native 33/33 + jArchi 11/11 + inspect_models 14/14, executed twice from clean initial states |
| `references/verification-safety.md` | Isolated regression matrix for verification gates: HOME/dropins isolation, staging ownership, checkout preservation, count/timeout gates, T10 selftest, final aggregate/commit gate |
| `references/installation.md` | Installation contract: pinned versions, full jArchi commit SHA, build provenance/commands, install paths, checksums, functional vs byte reproducibility, known limitations + mitigations, and documented vs implemented vs verified vs unverified vs blocked status |
| `scripts/check-prerequisites.sh` | Read-only deterministic prerequisite detection (Archi/jArchi/Xvfb/scripting provider/compatibility/completeness) with machine-readable output; no side effects |
| `scripts/install-archi.sh` | Idempotent install/verify of the official Archi 5.8.0 (skip if compatible present); requires the privileges/approval for `/opt/archi` |
| `scripts/install-jarchi.sh` | Idempotent build-from-pinned-source + install of jArchi to `~/.archi/dropins` (the verified `build-jarchi.sh` procedure + NLS/classpath fixes + CommonJS root) |
| `scripts/bootstrap.sh` | Single deterministic post-approval entry point: orchestrate detection → approved installs (build once, no rebuild between runs) → verification; idempotent, fail-fast, exit-0-on-error via output/artifact/persistence checks |

## 11. SKILL.md frontmatter conformance — open spec vs Hermes extensions

The open Agent Skills specification (https://agentskills.io/specification) requires only **two** frontmatter fields: `name` and `description` (`license`, `metadata`, `compatibility`, `allowed-tools` are optional). The `name` field must also match the parent directory and pass lowercase-alphanumeric-hyphen rules; `description` 1–1024 chars.

This skill additionally carries fields the open spec does **not** define — Hermes-specific authoring extensions required by Hermes' own tooling (`agent/skill_utils.py` loader, `skill_matches_platform`, `tests/skills/test_authoring_standards.py`):

| Field | Generic open spec | Native Hermes authoring requirement | Notes |
|---|---|---|---|
| `name` | Required | Required | Open spec; matches directory `archi`; lowercase/hyphen rules |
| `description` | Required | Required | Open spec; 56 chars, ends with `.`, no marketing words |
| `license` | Optional | Required (authoring test) | Generic optional field; value MIT |
| `version` | Not defined (appears only as optional `metadata.version` in spec examples) | Required (authoring test) | Hermes extension — kept top-level per `hermes-agent` convention |
| `author` | Not defined (spec example uses `metadata.author`) | Required (authoring test) | Hermes extension |
| `platforms` | Not defined (spec uses `compatibility`) | Required (authoring test) | Hermes extension; loader reads top-level `platforms` via `skill_matches_platform` |
| `metadata.hermes.tags` | `metadata` is an optional arbitrary key→string map (generic-optional) | Required (authoring test: `metadata.hermes.tags` or top-level `tags`) | Hermes convention inside generic `metadata` |
| `metadata.hermes.related_skills` | Not defined | Optional (dangling-link check if present) | Hermes extension |

**Distinction:** the open-spec fields present are `name`, `description`, and optional `license`. Everything else (`version`, `author`, `platforms`, `metadata.hermes.tags`, `metadata.hermes.related_skills`) is a **Hermes-specific extension**, not part of the open Agent Skills specification. The skill satisfies both the open spec (name + description) and Hermes' stricter native authoring requirements, with the Hermes-only fields deliberately distinguished rather than presented as open-standard mandates.