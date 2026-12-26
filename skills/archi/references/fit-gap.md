# Archi Native CLI — Architectural Fit-Gap Assessment

## Table of contents

- [1. Summary](#1-summary)
- [2. Approaches compared](#2-approaches-compared)
- [3. Evaluation basis — original operational acceptance criteria](#3-evaluation-basis--original-operational-acceptance-criteria)
- [4. Capability fit-gap matrix](#4-capability-fit-gap-matrix)
- [5. Detailed assessment per approach](#5-detailed-assessment-per-approach)
- [6. Recommendation rationale](#6-recommendation-rationale)
- [7. Sources](#7-sources)

## 1. Summary

Three approaches were evaluated against the original operational acceptance criteria for the official Archi CLI (Archi 5.8.0, build 202602181035):

- **A — Official Archi CLI + ArchiMate Open Exchange XML:** native, fully verified, zero-install, but read-mostly (no dedicated element/relationship/view CRUD provider; XML import can create content but is lossy on folder organisation and performs no ArchiMate semantic validation).
- **B — Official Archi CLI extended with jArchi:** adds full element/relationship/view CRUD, navigation, traversal and update via a jQuery-style JavaScript API, but jArchi's compiled binary is donor-only (not freely downloadable). At the time of the original assessment it was not installed; it has since been built from the pinned official MIT source (commit 9d9fe22f203561a7d24732fd90ea8fb71ee0328b) and installed, with T01–T11 verified. It still adds no ArchiMate semantic validation.
- **C — Combination (CLI + Open Exchange XML + jArchi):** the most capable; use the CLI for load/save/export/report/headless automation and jArchi for programmatic model manipulation. jArchi 1.12.0 is installed from the pinned source (approval obtained); the combination is the most capable.

**No approach provides ArchiMate semantic validation** — that remains a gap in all three and belongs to the `archimate` skill (relationship tables, derivation rules, restrictions).

## 2. Approaches compared

| Approach | Components | Install status in this env |
|---|---|---|
| **A** Official Archi CLI + Open Exchange XML | `/opt/archi/Archi` native CLI (`com.archimatetool.commandline.app`) + `--xmlexchange.import`/`--xmlexchange.export` | Installed; 33/33 verification tests pass |
| **B** Official Archi CLI extended with jArchi | A + jArchi plug-in (version 1.12, requires Archi 5.8+) + `--script.runScript` | jArchi 1.12.0 installed from pinned MIT source (9d9fe22f...); T01–T11 verified (`references/jarchi.md` §11) |
| **C** Combination | A + B, each used for what it does best | A installed; B jArchi 1.12.0 installed from pinned source (approval obtained) |

## 3. Evaluation basis — original operational acceptance criteria

The original assignment's operational acceptance criteria, restated:

- **Product identity:** official Archi executable positively identified; installed version established; native CLI application id verified; all commands use the verified official executable; no NLDD CLI invocation; no NLDD capability attributed to Archi CLI.
- **Capability coverage:** 100% of native CLI capabilities inventoried with correct syntax/semantics; reproducible verification tests or documented blockers; unsupported operations explicitly identified; optional extensions distinguished.
- **Operational competence:** all supported native operations practically demonstrated; correct invocation and provider execution verified; successful and unsuccessful scenarios demonstrated; generated artifacts independently inspected/validated; locale-dependent behaviour understood; limitations accurately represented.
- **Verification:** all executable verification tests pass; suite runs twice from equivalent clean states; machine-readable results; expected vs actual recorded; independently reproducible; no unverified capability presented as verified.

Plus the operational boundaries (what the CLI can/cannot do independently): create/load/save models; create/update/remove elements, relationships, views, properties/documentation; navigate relationships; validate integrity/semantics; export human-readable docs; export machine-readable data.

## 4. Capability fit-gap matrix

| Criterion | A: CLI + Open Exchange XML | B: CLI + jArchi | C: Combination |
|---|---|---|---|
| Product identity / official executable | ✓ Verified | ✓ Verified (CLI part) | ✓ Verified (CLI part) |
| Load / save a model | ✓ Verified | ✓ (via CLI + jArchi load/save) | ✓ Verified |
| Create model from empty/template | ✓ Verified | ✓ | ✓ Verified |
| Import model / CSV / Open Exchange XML | ✓ Verified | ✓ (jArchi `$.model.load`/`model.merge`) | ✓ Verified |
| Export CSV / Open Exchange XML / HTML / Jasper | ✓ Verified | — | ✓ Verified |
| Create new elements/relationships/views | △ Via import only (new ids created; folder org not preserved; lossy) | ✓ Direct API (`createElement`/`createRelationship`/`createArchimateView`) | ✓ Best of both |
| Update elements/relationships | △ Via import (id-based reconciliation) | ✓ Direct (`.attr`/`.prop`/field assignment) | ✓ |
| Delete elements/relationships | ✗ No | ? Unclear (doc: deletion semantics unresolved) | ? Unclear |
| Manage properties/documentation | △ Via import only | ✓ Direct (`.prop`, `documentation`) | ✓ |
| Create/modify views/diagrams | △ Via import only | ✓ Direct API | ✓ |
| Navigate relationships (incoming/outgoing) | ✗ No | ✓ (`.inRels`/`.outRels`/`.source`/`.target`) | ✓ |
| Graph traversal / dependency analysis | ✗ No | ✓ (selectors + traversal) | ✓ |
| Validate model integrity | ✗ No provider | ✗ No dedicated API | ✗ No |
| ArchiMate semantic validation | ✗ No provider | ✗ No validator | ✗ No (gap in all three) |
| Human-readable documentation export | ✓ Verified (HTML/Jasper) | — | ✓ Verified |
| Machine-readable data export | ✓ Verified (CSV/Open Exchange XML) | — | ✓ Verified |
| Sequential provider execution | ✓ Verified (priorities 10→50) | ✓ (script runs at priority 30) | ✓ |
| Error handling / deterministic detection | ✓ Verified (exit codes unreliable; use output+artifacts) | △ JS try/catch + merge messages | ✓ (CLI part) |
| Headless / automated execution | ✓ Verified (`xvfb-run -a`, DISPLAY unset) | △ Requires jArchi install + Xvfb | ✓ (CLI part) |
| Install / configuration changes required | None | Install donor-only jArchi binary | Install jArchi |
| Licensing / cost | None (Apache-ish open Archi) | Donor-only binary; MIT source | Donor-only binary for jArchi part |
| Practically verified (this env) | ✓ 33/33 native | ✓ T01–T11 jArchi (1.12.0 from pinned source) | ✓ CLI + T01–T11 (semantic validation still absent) |

Legend: ✓ fully supported/verified; △ partially / via workaround; ✗ not supported; ? uncertain.

## 5. Detailed assessment per approach

### Approach A — Official Archi CLI + Open Exchange XML (native, verified)

**Strengths:**
- Zero install; uses only the verified `/opt/archi/Archi` executable.
- All 10 native providers practically verified (33-test suite, run twice from clean states, PASS).
- Headless via `xvfb-run -a` with `DISPLAY` unset — verified.
- Machine-readable export (CSV, Open Exchange XML) and human-readable docs (HTML, Jasper) — verified.
- Deterministic failure detection via console output + artifact assertions (exit codes unreliable — verified behaviour).

**Gaps:**
- No dedicated element/relationship/view CRUD provider.
- Open Exchange XML import *can* create new elements, relationships and views (verified), but folder organisation is **not** identity-preserved (Archi regroups into standard layer folders with regenerated IDs) and import performs **schema/XSD referential-integrity validation only, not ArchiMate semantic validation**.
- CSV import is reconcile-only (creates nothing into an empty model).
- Exit codes are unreliable (0 on many failures); must check output + artifacts.

**Verdict:** satisfies all "export/report/load/save/headless/automation" criteria and partially satisfies "create new content" (via import, lossy on organisation). Fails "navigate relationships", "graph traversal", "validate integrity/semantics", "direct CRUD/update/delete".

### Approach B — Official Archi CLI extended with jArchi

**Strengths (now practically verified for T01–T11):**
- Full element/relationship CRUD: `model.createElement`, `model.createRelationship`, `.attr`, `.prop`, field assignment.
- View CRUD: `model.createArchimateView`, `View.add`, `View.createObject`, `View.duplicate`.
- Relationship navigation: `.inRels`, `.outRels`, `.rels`, `.source`, `.target`.
- Graph traversal/dependency analysis: selectors + `.children`/`.parent`/`.find`/`.filter`.
- Properties/documentation: `.prop`, `documentation`.
- Model load/save/merge: `$.model.load`, `model.save`, `model.merge` (with `messages`).
- Deterministic scripted execution; JS `try/catch`.

**Gaps:**
- jArchi compiled binary is **donor-only** (Patreon $5+/mo or PayPal); not freely downloadable; must not be redistributed. It has since been built from the pinned MIT source (commit 9d9fe22f...) and installed.
- `script.runScript` provider is available (verified T01–T11).
- No deletion API clarity (wiki: deletion semantics unresolved).
- **No ArchiMate semantic validation** (same gap as CLI).
- Runs inside Archi process → headless still needs Xvfb.
- Practically verified for T01–T11; source/documented claims outside those tests remain not independently verified.

**Verdict:** closes the CRUD/navigation/traversal/update gaps but introduces an install/licensing dependency and does not close the semantic-validation gap.

### Approach C — Combination (CLI + Open Exchange XML + jArchi)

**Strengths:**
- CLI handles load/save/export/report/headless automation (verified).
- jArchi handles programmatic element/relationship/view CRUD, navigation, traversal, properties/documentation (verified T01–T11).
- Each tool used for what it does best; Open Exchange XML remains the standards-based interchange format.

**Gaps:**
- jArchi 1.12.0 is installed from the pinned MIT source (approval obtained); the donor-only compiled binary is not redistributed.
- **ArchiMate semantic validation remains a gap in all three approaches.**
- Element deletion semantics uncertain in jArchi.

**Verdict:** most capable overall and now available; the semantic-validation gap remains.

## 6. Recommendation rationale

- **Adopt Approach A as the baseline** — it is fully verified, requires no install, and already satisfies most operational criteria (load/save/export/report/headless/automation/deterministic failure detection). The 33-test verification suite is the reproducible acceptance artifact.
- **Adopt Approach C (now installed) if programmatic model manipulation (create/update elements/relationships/views, relationship navigation, graph traversal) is a hard requirement.** jArchi 1.12.0 is built/installed from the pinned MIT source (commit 9d9fe22f...); the donor-only compiled binary is not redistributed.
- **Do not present any approach as providing ArchiMate semantic validation.** That gap exists in A, B and C and must be addressed separately (the `archimate` skill covers relationship tables, derivation rules, restrictions; enforcement is not available in either tool).
- **Prefer direct, supported operations and open standards:** the Open Exchange XML format is the standards-based interchange mechanism; use it for import/export rather than custom model-manipulation software. The NLDD CLI remains explicitly prohibited.

## 7. Sources

| Source | URL | Relevance |
|---|---|---|
| Archi CLI wiki | https://github.com/archimatetool/archi/wiki/Archi-Command-Line-Interface | Provider priorities, current model, headless guidance, provider reference |
| `references/providers.md` | skill-local | Verified native provider behaviours (this installation) |
| `references/jarchi.md` | skill-local | jArchi compatibility, licensing, installation, capability matrix (source-documented) |
| Official jArchi announcement | https://www.archimatetool.com/blog/2018/07/02/jarchi/ | Distribution/licensing; Nashorn; jQuery-style API |
| Official Archi plug-ins page (jArchi) | https://www.archimatetool.com/plugins/#jArchi | jArchi 1.12; requires Archi 5.8+; Patreon/PayPal binary distribution |

**Verification boundary:** Approach A capabilities are practically verified (33/33 native tests, twice from clean states). jArchi 1.12.0 (built from pinned MIT source 9d9fe22f...) is practically verified for T01–T11 (twice clean); source/documented claims outside those tests remain not independently verified. The original gap-analysis assumption that jArchi was not installed is superseded by the installed build; the no-semantic-validation conclusion still holds.