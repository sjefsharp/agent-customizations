# Archi Native CLI — jArchi Capability Assessment (documented + practically verified)

## Table of contents

- [1. Summary](#1-summary)
- [2. Product identity and compatibility](#2-product-identity-and-compatibility)
- [3. Installation requirements](#3-installation-requirements)
- [4. Licensing and costs](#4-licensing-and-costs)
- [5. Native CLI integration (`script.runScript`)](#5-native-cli-integration-scriptrunscript)
- [6. Headless execution through Xvfb](#6-headless-execution-through-xvfb)
- [7. Capability matrix (documented vs practically verified)](#7-capability-matrix-documented-vs-practically-verified)
- [8. Capability detail](#8-capability-detail)
- [9. Gaps relative to the `archi` CLI](#9-gaps-relative-to-the-archi-cli)
- [10. Sources](#10-sources)
- [11. Practical verification in this environment](#11-practical-verification-in-this-environment)

## 1. Summary

jArchi (version 1.12) is the official JavaScript scripting plug-in for Archi, developed by the Archi maintainers (Phil Beauvoir, J-B Sarrodie) and hosted at https://github.com/archimatetool/archi-scripting-plugin. It runs **inside** the Archi application and exposes a jQuery-style `$` API over the current ArchiMate model.

**Key compatibility finding:** jArchi 1.12 "Requires Archi 5.8 or later" (official plugins page), so it is compatible with the installed Archi 5.8.0 (build 202602181035).

**Key licensing finding:** the source code is freely available on GitHub under the MIT licence; the compiled ready-to-use `.archiplugin` binary (with example scripts) is distributed only to Patreon members ($5+/month) and PayPal contributors, i.e. it is **not freely downloadable** and must not be redistributed. This environment therefore **builds jArchi from the MIT source** (preferred upstream build process) rather than using the donor-only binary.

**Key verification status (updated):** jArchi 1.12 was **built from the official source, installed into the per-user dropins, and practically verified** via `scripts/verify-jarchi-cli.sh` (T01–T11, all pass) and the combined `scripts/verify-all.sh` (native 33/33 + jArchi 11/11, twice from clean states). The rows below distinguish **documented** capability (from the sources in §10) from **practically verified** capability (exercised by the suite in §11). The native ArchiMate model remains the Single Source of Truth; jArchi is a technical toolchain extension, and ArchiMate semantic validation is the `archimate` skill's responsibility (not asserted here).

## 2. Product identity and compatibility

| Fact | Value | Source |
|---|---|---|
| Product | jArchi — Scripting for Archi (official plug-in) | archimatetool.com/plugins |
| Version | 1.12 | archimatetool.com/plugins |
| Minimum Archi version | Archi 5.8 or later | archimatetool.com/plugins |
| Installed Archi | 5.8.0 (build 202602181035) | installed plugins |
| Compatible with installed Archi? | **Yes** (5.8.0 >= 5.8) | plugins page + installed version |
| Scripting engine | Nashorn (documented) — **built with GraalJS** for this environment | official blog + build |
| API style | jQuery-style `$` over the current model | official blog + wiki |
| Runs where | Inside the Archi process (GUI or headless) | wiki |

## 3. Installation requirements

- Obtain the compiled `.archiplugin` (Patreon member $5+/month, or PayPal contributor) **or** build from the MIT-licensed GitHub source. This environment **builds from source** (no paid anything).
- In Archi GUI: Help → Manage Plug-ins… → Install New… → select the `*.archiplugin` (or `*.zip`) → allow Archi to restart.
- Alternative (Linux): manually copy the plug-in's `*.jar` files into Archi's `dropins` folder (`~/.archi/dropins` on Linux, per `Archi.ini`). **This environment builds the OSGi bundles and installs them there.**
- External Java jars can be added to the runtime classpath: `Java.addToClasspath("…")` (GraalVM engine) or `-Dnashorn.args=-cp …` in `Archi.ini` (Nashorn engine).
- A restart of Archi is required after installation. (Headless CLI reads dropins on startup; no interactive restart needed for CLI runs.)

## 4. Licensing and costs

| Aspect | Terms | Source |
|---|---|---|
| Source code | GitHub, MIT licence (freely usable) | official blog + wiki |
| Compiled binary (`.archiplugin` + examples) | Patreon members ($5+/month) or PayPal contributors; "relatively small donation" post-beta | official blog + plugins page |
| Example scripts | "HUMANS" licence: can't redistribute; can't use commercially unless obtained from official Archi distribution channels | official blog |
| Binary redistribution | Not permitted ("binary distribution … is not shared") | official blog |
| **This environment** | Built from MIT source; commons-cli bundled (Apache-2.0); **no paid subscription, donation, or purchase** | this task |

## 5. Native CLI integration (`script.runScript`)

- jArchi scripts run inside Archi. When the jArchi plug-in is installed (built from source here and installed in `~/.archi/dropins`), Archi's CLI registers the `script.runScript` provider: `--script.runScript <script file>`.
- The stock Archi CLI **does not** ship this provider; it appears only after jArchi is installed. It is **documented in the official CLI wiki** and now **practically verified** (present in `--help`, executes headless — see §11).
- Provider priority (per the official CLI wiki): load/create model (10) → import (20) → run script (30) → export/report (40) → save model (50). So a script can run after a model is loaded/imported and before export/save. `--saveModel` (priority 50) captures the script's final in-memory state; a script must not call `model.save()` to avoid rewriting the loaded fixture (the suite relies on `--saveModel` for per-test output).

## 6. Headless execution through Xvfb

- jArchi executes inside the Archi process, so it inherits Archi's headless requirement: a display (real or virtual via Xvfb/`xvfb-run -a`) is needed on Linux.
- The official Archi CLI headless guidance (Xvfb or `xvfb-run`) applies equally to a headless `script.runScript` invocation. **Practically verified**: `env -u DISPLAY xvfb-run -a /opt/archi/Archi -application com.archimatetool.commandline.app --loadModel … --script.runScript …` executes scripts (T02).

## 7. Capability matrix (documented vs practically verified)

| Capability | Documented (jArchi wiki/blog) | Practically verified (this environment) | Notes |
|---|---|---|---|
| Create elements | Yes — `model.createElement(type, name[, folder])` | **Yes (T03)** | kebab-case type, e.g. `business-actor`; stable `id-*` |
| Create relationships | Yes — `model.createRelationship(type, name, source, target[, folder])` | **Yes (T03/T06)** | directionality correct; persists |
| Update elements / relationships | Yes — `.attr()`, `.prop()`, direct field assignment (`o.name`, `o.documentation`) | **Yes (T05/T08)** | `.prop`, `.documentation`, removeProp |
| Manage documentation & properties | Yes — `documentation`, `.prop(key[, value])`, `.removeProp(key)` | **Yes (T05)** | set/get/remove + persistence |
| Delete elements / relationships | Unclear — API Overview flags deletion semantics as unresolved | **Yes (T04)** — `delete()` 0-arg **cascades** to relationships | `delete(false/true)` is diagram-object-only |
| Create views | Yes — `model.createArchimateView(name[, folder])`, `View.add()`, `View.createObject()`, `View.duplicate()` | **Yes (T08)** | view + objects + connection persist |
| Modify views | Yes — `View.add`, `viewpoint`, visual-object methods | **Yes (T08)** | add 3rd object on modify |
| Incoming relationship navigation | Yes — `.inRels(type)` | **Yes (T03/T04)** | on Collection: `$(el).inRels()` |
| Outgoing relationship navigation | Yes — `.outRels(type)` | **Yes (T03/T04)** | `$(el).outRels()` |
| Relationship source/target | Yes — `.source`, `.target`, `.sourceEnds()`, `.targetEnds()`, `.ends()` | **Yes (T03)** | `rel.source/target.id` |
| Graph traversal / dependency analysis | Yes — `.children()`, `.parent()`, `.parents()`, `.find()`, `.filter()`, selectors | **Yes (T03/T06/T07)** via `$()` + `.filter/.first` | traversal confirmed |
| Model load / save | Yes — `$.model.load(path)`, `model.save([path])`, `model.merge()` | **Yes (T06/T10)** via CLI `--saveModel` + reload | suite relies on `--saveModel` |
| Model integrity verification | No dedicated API | N/A (not a validator) | semantic validation = archimate skill |
| ArchiMate semantic validation | No — not a validator | **No (correctly not asserted)** | same gap as CLI |
| Deterministic execution | Yes, given same model + script (JS) | **Yes (T09/T10/T11)** | try/catch; read-only; idempotent |
| Automated regression testing | Possible via scripts + `script.runScript` + assertions | **Yes (T01–T11 suite)** | headless under xvfb-run |

## 8. Capability detail

### Element and relationship CRUD
- **Create:** `model.createElement("business-actor", "Oscar")`, `model.createRelationship("assignment-relationship", "Assigned to", actor, role)`. Verified (T03): stable `id-*` IDs, correct `rel.source/target`, `$(a).outRels()`/`$(b).inRels()` counts.
- **Read:** `$("element")`, `$("#<id>")`, `.attr("name")`, `.prop("key")`, `.source`, `.target`, `.inRels()`, `.outRels()`.
- **Update:** `.attr("name", "x")`, `.prop("key", "value")`, `o.documentation = "…"`.
- **Delete:** `element.delete()` (0 args) **cascades** to the element's relationships (verified T04: 7/5 → 6/4, target `inRels` → 0). `delete(false/true)` is diagram-object-only (keep children).

### Documentation and property management
- Documentation is a first-class attribute: readable/settable (`o.documentation`). Verified (T05): set/get + persistence through save/reload.
- User properties: `.prop(key)` getter, `.prop(key, value)` setter, `.removeProp(key)` remover. Verified (T05): after removeProp, `prop` returns `null` (not "none") — the suite asserts `null`.

### Canonical identity preservation
- Elements and relationships carry an `id` (`id-*`); the ID selector `$("#<id>")` selects by it. Import/merge (`model.merge()`) operate by identity. (Merge not exercised by the current suite; identity/ID verified on create.)

### Relationship navigation and graph traversal
- `.inRels(type)` / `.outRels(type)` / `.rels()` (on the Collection: `$(el).inRels()`); `.source` / `.target` / `.sourceEnds()` / `.targetEnds()` / `.ends()`. Verified (T03/T04).
- `.children()`, `.parent()`, `.parents()`, `.find()`, `.filter()` plus name/type/id/`*` selectors for traversal/analysis. Verified via `$("…").filter(...).first()` (T05/T06/T07/T09/T11).

### View creation and modification
- `model.createArchimateView(name[, folder])`; `View.add(element, x, y, w, h[, autoNest])`, `View.add(relationship, sourceObj, targetObj)`, `View.createObject(...)`, `View.duplicate()`. Verified (T08): view created, 3 objects (2 + 1 added on modify), 1 connection child persisted, relationship present.
- Viewpoint: `view.viewpoint` (get/set); `view.isAllowedConceptForViewpoint()`.
- **Quirk (1.12.0):** the connection created via `view.add(rel, srcObj, tgtObj)` persists (visible in `children()` total and the Open Exchange XML `sourceConnection`) but `children("connection")` type-filter and the connection `.relationship` accessor return 0/none. Use `children()` total or the XML to confirm connections.

### Model integrity and semantic validation
- jArchi is a query/edit scripting layer over Archi's EMF-based model; documented "as we'd like it to be" and not everything is implemented.
- **No ArchiMate semantic-validation API** — jArchi does not enforce relationship tables, derivation rules, or restrictions. (An invalid relationship *direction* is still rejected by EMF with a clear error — see T09 — but that is structural, not full semantic validation.) Semantic validation = `archimate` skill.

### Determinism and error handling
- JavaScript inside the Archi process; standard `try/catch`. Verified (T09): invalid relationship direction is caught and NOT persisted. **The Archi CLI exits 0 even when a script throws** — detect via output/model, not exit code.
- `model.merge()` returns a `messages` array; `model.createSpecialization()` throws on duplicate name/type. (Merge/duplicate not exercised by the current suite.)

### Manifest-driven realization script pattern (deterministic, manifest → native model + views)

Use this when an approved Motivation Manifest must be realized as a native `.archimate` with viewpoints. Generate the `.ajs` in Python from the manifest (embed the JSON; avoid file parsing inside GraalJS), run it via `--script.runScript`, and save via `--saveModel`.

1. Create all elements first. Keep proxies keyed by manifest ID: `els[e.id] = model.createElement(kebabType, e.name)`; set `manifestId`, `status`, `traceability`, and `documentation`.
2. Create all relationships. Keep a wrapper keyed by relationship manifest ID: `rels[r.id] = {rel: model.createRelationship(kebabType, name, els[r.source], els[r.target]), source: r.source, target: r.target}`. **Never use `rel.source`/`rel.target` as dictionary keys for manifest IDs** — they are element proxies, not manifest IDs; that caused a view-build failure (`MISSING_DIAGRAM_OBJECT`) in a prior realization.
3. Create views. Add elements with `view.add(els[id], x, y, w, h)` and capture the returned diagram objects; add connections with `view.add(rel, srcDiagramObj, tgtDiagramObj)` using those objects, not the model elements.
4. Count objects with `$(view).children("element").size()`; count total children with `$(view).children().size()` (objects + connections). In jArchi 1.12.0 `children("connection")` returns 0; use the total or Open Exchange XML `sourceConnection`.
5. Print explicit markers (`REALIZE_ELEMENTS`, `REALIZE_RELATIONSHIPS`, `REALIZE_VIEW=... OBJECTS=... CHILDREN_TOTAL=...`, `REALIZE_OK=e/r/v`). The Archi CLI exits 0 even when a script throws; verify markers and a read-only reopen, not the exit code.
6. Read-only reopen: `--loadModel <native> --script.runScript <verify.ajs>` with **no `--saveModel`**; assert element/relationship/view counts, every manifest ID present, and exact source/target manifest IDs per relationship. This is the fidelity check; the native model is authoritative.

Additional pitfalls:
- 3-arg `createElement(type, name, folder)` creates but does not relocate into the folder (lands at root); use a flat root model or create folders separately.
- An invalid relationship direction is rejected structurally, but jArchi has no semantic validator; semantic validation remains the `archimate` skill's `validate_model.py`.
- A generated `.ajs` that writes to a model loaded with `--loadModel` and also `--saveModel` rewrites that model; for verification use no `--saveModel`.

### Automated regression testing

- Achieved via `scripts/verify-jarchi-cli.sh` (T01–T11) run headless under `xvfb-run -a`; combined with the native suite by `scripts/verify-all.sh` (twice from clean states).

## 9. Gaps relative to the `archi` CLI

| Gap | CLI alone | CLI + jArchi (this environment) |
|---|---|---|
| Create elements/relationships/views | Only via Open Exchange XML / Archi-model import | Yes, directly via `model.createElement`/`createRelationship`/`createArchimateView` (verified) |
| Update arbitrary attributes programmatically | No dedicated provider | Yes (`.attr`, `.prop`, field assignment) (verified) |
| Delete elements/relationships | No | Yes, `delete()` 0-arg cascades (verified) |
| Traverse relationships (incoming/outgoing) | No | Yes (`.inRels`/`.outRels` on Collection) (verified) |
| Graph traversal / dependency analysis | No | Yes (selectors + traversal) (verified) |
| ArchiMate semantic validation | No | No (correctly not asserted) |
| Deterministic model manipulation | Import-based (side effects hard to predict) | Scripted, repeatable (verified) |
| Headless `script.runScript` | Provider not installed (native) | Provider present via jArchi build+install (verified) |
| Documented **jArchi 1.12 gaps** | — | 3-arg `createElement(type,name,folder)` does not relocate into folder (lands at root); `children("connection")` type-filter + connection `.relationship` accessor return 0/none |

## 10. Sources

| Source | URL | What it establishes |
|---|---|---|
| Official Archi plug-ins page (jArchi) | https://www.archimatetool.com/plugins/#jArchi | jArchi 1.12; requires Archi 5.8 or later; capability list; Patreon/PayPal distribution of compiled binary; installation via Manage Plug-ins / dropins; MIT source on GitHub |
| Official jArchi announcement | https://www.archimatetool.com/blog/2018/07/02/jarchi/ | Nashorn engine; jQuery-style `$` API; read/write name, documentation, properties, colour, font; donation-based binary distribution; MIT source; HUMANS licence for examples |
| jArchi wiki home | https://github.com/archimatetool/archi-scripting-plugin/wiki | Pointer to Quick Start, API docs, Runtime Options, Change Log |
| jArchi API Overview | https://github.com/archimatetool/archi-scripting-plugin/wiki/jArchi-API-Overview | Two API layers (internal EMF + jArchi); mutator/accessor methods; deletion semantics unresolved; focus on model content; views as groups |
| jArchi Collection | https://github.com/archimatetool/archi-scripting-plugin/wiki/jArchi-Collection | Selectors (`$()`, name/type/id/`*`/concept/element/relationship/view); navigation `.inRels`/`.outRels`/`.rels`/`.source`/`.target`; traversal `.children`/`.parent`/`.find`/`.filter`; attributes `.attr`/`.prop`/`.removeProp` |
| Model | https://github.com/archimatetool/archi-scripting-plugin/wiki/Model | `model.createElement`, `model.createRelationship`, `model.createArchimateView`, `$.model.load`, `model.save`, `model.merge`, `model.createSpecialization` |
| Elements | https://github.com/archimatetool/archi-scripting-plugin/wiki/Elements | `.duplicate`, `.merge`, `.specialization` |
| Relationships | https://github.com/archimatetool/archi-scripting-plugin/wiki/Relationships | `.source`, `.target`, `.accessType`, `.associationDirected`, `.influenceStrength`, `.merge` |
| View | https://github.com/archimatetool/archi-scripting-plugin/wiki/View | `View.add`, `View.createObject`, `View.createConnection`, `View.duplicate`, `view.viewpoint`, `isAllowedConceptForViewpoint` |
| Runtime Options | https://github.com/archimatetool/archi-scripting-plugin/wiki/Runtime-Options | GraalVM `Java.addToClasspath`; Nashorn `-Dnashorn.args=-cp` in `Archi.ini` |

## 11. Practical verification in this environment

**Build & install (no new system dependencies; no paid anything):**
- Source: official `github.com/archimatetool/archi-scripting-plugin`, jArchi **1.12.0** (pinned, compatible with Archi 5.8.0). MIT licence verified from the source/repo; commons-cli (Apache-2.0) bundled; GraalJS engine included in the main bundle.
- Build: `scripts/build-jarchi.sh <repo> <stage>` compiles the two OSGi bundles (main with GraalJS; commandline `script.runScript` provider) and assembles jars with real OSGi manifests (`Bundle-SymbolicName`, `Require-Bundle`, `Bundle-ClassPath`). Install: copy the two jars into `~/.archi/dropins`.
- Build facts that mattered: `jar cfm` (not `jar cf`) to preserve OSGi manifests; `Bundle-ClassPath: .,commons-cli.jar` (the `.` is the jar root); copy `messages.properties` into both jars (fixes `NLS missing message`); create `~/Documents/Archi/scripts` (CommonJS root) or scripts fail with "Invalid CommonJS root folder".
- **Verification isolation/ownership:** `verify-all.sh` exports an isolated HOME under `$BASE/home` (Archi.ini resolves dropins to `%user.home%/.archi/dropins`), installs there, and never touches the active `~/.archi/dropins`; it builds in an owned staging and preserves any pre-existing checkout. `build-jarchi.sh` refuses a non-empty unowned staging and removes only its own build outputs.

**Verification suite — `scripts/verify-jarchi-cli.sh` (T01–T11, all pass, exit 0):**
- T01 provider registration (`script.runScript` in `--help`); T02 headless execution under `xvfb-run -a` (DISPLAY unset); T03 CRUD create + stable IDs + directionality + in/out nav + save/reload count-delta; T04 deletion cascade (`delete()` 0-arg: 7/5 → 6/4, target `inRels` → 0); T05 properties/docs + removeProp (`null` after removal) + persistence; T06 save/reload persistence (5/4 → 7/5, all present); T07 folder preservation + subfolder creation; T08 view creation/modification (3 objects + 1 connection child) + relationship persistence; T09 deterministic failure (invalid relationship direction caught via try/catch, not persisted); T10 no-mutation (read-only script leaves model unchanged); T11 idempotency (re-setting a property constant keeps counts stable).
- Fixtures are generated fresh per run (`make-fixture-valid.py` — integrity-check-passing: Goal in a Motivation folder so `model.save()`/`--saveModel` is not blocked by the folder-type violation). Scripts do not call `model.save()` (they rely on `--saveModel` to per-test outputs), so the pristine fixture is never rewritten and each test starts from the same base. Expected results are deltas from a baseline read + explicit presence checks (not hardcoded absolute counts).
- **Suite is deterministic and self-contained.** A previous failure mode (tests accumulating into the shared fixture via in-script `model.save()`) was eliminated by removing `model.save()` and relying on `--saveModel`.

**Combined runner — `scripts/verify-all.sh`:** native 33/33 (`verify-archi-cli.sh`) + jArchi 11/11 (`verify-jarchi-cli.sh`), executed **twice from equivalent clean initial states** (builds jArchi once, then runs both suites twice from fresh fixtures/outputs with a settled system — no per-run rebuild), with a final pass/fail. (This environment runs it twice and confirms reproducibility.)

**Key verified quirks / gaps to remember:**
1. `element.delete()` 0-arg cascades to relationships; `delete(false/true)` is diagram-object-only.
2. Navigation is on the Collection (`$(el).inRels()/outRels()`), not on the element proxy with a selector.
3. `view.add(rel, srcObj, tgtObj)` persists a connection, but `children("connection")` type-filter and `.relationship` accessor return 0/none in 1.12.0 (use `children()` total / Open Exchange XML `sourceConnection`).
4. 3-arg `createElement(type, name, folder)` creates but does NOT relocate into the folder (lands at root) — folder PRESERVATION and `FolderProxy.createFolder` DO work.
5. The Archi CLI exits `0` even when a script throws — detect via output/model (e.g. try/catch + T09_REJECTED marker), not exit code.
6. `removeProp` makes `prop` return `null` (assert `null`, not `"none"`).
7. Read-only script + `--saveModel` = no unintended mutation; re-setting a property constant is idempotent (count stable).

### Headless suite hardening — flock serialization, fixture validation, T02 strengthening (implemented)

- **Shared flock lockfile convention:** `/tmp/archi-cli.lock` (override via `ARCHI_LOCK`), used by both `verify-jarchi-cli.sh` (`jrun` → T01–T11 + `counts`) and `verify-archi-cli.sh` (`run_cli`/`run_direct` → T01–T33) to serialize every Archi+jArchi operation that shares `~/.archi`. Bounded acquisition (60s → explicit `LOCK_TIMEOUT`/exit 75) and bounded execution (180s jArchi / 120s native → explicit timeout error), explicit failure reporting, no retry, no `-Dosgi` (rejected: complex, parallel not a requirement, and area isolation can break model loading).
- **T02 strengthening:** assert the success marker AND `BASE_ELEMS`/`BASE_RELS` equal the fixture counts (via `counts`) AND no `Could not load model` — a startup marker alone is insufficient (it prints before model access).
- **Fixture validation:** after generation, assert exists/non-empty, loadable via `counts`, and expected content `ELEMS=5 RELS=4 FOLDERS=9 VIEWS=2` before any test; a generation step writing empty files (wrong script path) would otherwise surface as `Could not load model` and false attribution.
- **Guard notes:** fixtures are generated fresh per run via `make-fixture-valid.py` (integrity-passing). When stress-testing, pass required paths/env to `xargs -P` workers and verify the fixture is valid before attributing failures to tooling/flags (missing env/paths in workers yields empty model paths → misclassified failures).

**Architectural boundary (unchanged):** the native ArchiMate model is the Single Source of Truth; jArchi is a technical toolchain extension; Open Exchange XML is the standards-based interchange; ArchiMate semantic validation is the `archimate` skill's responsibility (not asserted by jArchi).