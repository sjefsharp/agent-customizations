# Archi Native CLI — Provider Reference

## Table of contents

- [Provider execution order](#provider-execution-order)
- [1. Create Empty Model](#1-create-empty-model)
- [2. Load Model](#2-load-model)
- [3. Save Model](#3-save-model)
- [4. Import an Archi Model](#4-import-an-archi-model)
- [5. Import from CSV](#5-import-from-csv)
- [6. Import from Open Exchange XML](#6-import-from-open-exchange-xml)
- [7. Export to CSV](#7-export-to-csv)
- [8. Export to Open Exchange XML](#8-export-to-open-exchange-xml)
- [9. HTML Reports](#9-html-reports)
- [10. Jasper Reports](#10-jasper-reports)
- [Not installed in this build](#not-installed-in-this-build)

Applies to the official Archi application installed at `/opt/archi/Archi`, version 5.8.0 (build 202602181035), native CLI application id `com.archimatetool.commandline.app`.

Every provider below was discovered through the installed `--help` output and practically verified with `scripts/verify-archi-cli.sh`.

Base invocation (Linux, headless via `xvfb-run -a`; or `export DISPLAY=:0.0` when an X server is available):

```bash
xvfb-run -a /opt/archi/Archi \
  -application com.archimatetool.commandline.app \
  -consoleLog \
  -nosplash \
  [options...]
```

## Provider execution order

Providers run by priority, not command-line argument position:

| Priority | Phase | Providers |
|---|---|---|
| 10 | Load or create model | `--createEmptyModel`, `--loadModel` |
| 20 | Import | `--csv.import`, `--importModel`, `--xmlexchange.import` |
| 30 | Run script | `script.runScript` — **not installed** |
| 40 | Report or export | `--csv.export`, `--xmlexchange.export`, `--html.createReport`, `--jasper.createReport` |
| 50 | Save model | `--saveModel` |

Repeated identical options: first occurrence wins (verified for `--saveModel`).

## 1. Create Empty Model

- **Option:** `--createEmptyModel [*.architemplate file]`
- **Purpose:** Create an empty model and set it as the current model; optionally from an `.architemplate` template.
- **Syntax:** `--createEmptyModel` or `--createEmptyModel /path/to/template.architemplate`
- **Preconditions:** None.
- **Required inputs:** None.
- **Optional inputs:** Template file path.
- **Expected outputs:** Console line `[Core] Created empty model` (or `... from template ...`). Current model is now the empty model.
- **Execution order:** Priority 10 — runs before imports, exports, saves.
- **Dependencies:** None.
- **Side effects:** None on disk until combined with `--saveModel`.
- **Failure conditions:** None observed.
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified.
- **Evidence:** `[Core] Created empty model`; saved file 1015 bytes containing `<archimate:model ...>`. With template: model contains template folders (Strategy, Business).

## 2. Load Model

- **Option:** `--loadModel <*.archimate file>`
- **Purpose:** Load an Archi model from file and set it as the current model.
- **Syntax:** `--loadModel /path/to/model.archivate`
- **Preconditions:** File must exist and be a valid ArchiMate XML model.
- **Required inputs:** Existing readable model file.
- **Expected outputs:** `[Core] Loaded model: '<model name>'`.
- **Failure conditions (observed):**
  - Missing file: silent, no `Loaded model` line, exit 0. No current model is set.
  - Invalid XML: `SAXParseException` / `Could not load model` in output, exit 0. No current model.
- **Exit behaviour:** Exit 0 even on failure — check console output and artifacts.
- **Version:** 5.8.0 — verified.
- **Evidence:** Loaded the 96-element fixture model; missing file produced no error text; invalid file produced a SAXParseException stack.

## 3. Save Model

- **Option:** `--saveModel <*.archimate file>`
- **Purpose:** Save the current model to file.
- **Syntax:** `--saveModel /path/to/out.archivate`
- **Preconditions:** A current model must exist (empty models can be created/loaded first).
- **Required inputs:** Output path.
- **Expected outputs:** `[Core] Saved model to '<path>'`.
- **Side effects:** Writes/overwrites the output file.
- **Failure conditions (observed):** With no current model, `--saveModel` exits 0 but produces no output file — nothing is saved. Repeated `--saveModel`: only the first path is used.
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified.

## 4. Import an Archi Model

- **Options:** `--importModel <*.archimate file>` plus `--importModel.update` and `--importModel.updateAll`
- **Purpose:** Import an Archi model into the current model.
- **Syntax:** `--importModel /path/to/source.archivate` [--importModel.update] [--importModel.updateAll]
- **Preconditions:** A current model must exist.
- **Required inputs:** Source model file.
- **Semantics:** Without `.update` the imported content is merged into the current model. With `.update`, imported content updates/replaces. With `.updateAll`, documentation and properties of model and top-level folders are updated.
- **Expected outputs:** `[Model Import] Model Imported!`.
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified (import of 96-element model; update and updateAll both ran cleanly).

## 5. Import from CSV

- **Option:** `--csv.import <*.csv file>`
- **Purpose:** Import data from CSV into the current model.
- **Syntax:** `--csv.import /path/to/elements.csv` or a CSV export directory containing `elements.csv`/`properties.csv`/`relations.csv`
- **Preconditions:** A current model must exist.
- **Required inputs:** CSV file or export directory produced by `--csv.export`.
- **Semantics (verified):** Reconciles by element ID against the existing model. Importing into an **empty** model persisted nothing (model stayed 1015 bytes). Importing the same export back onto its source model left the element set identical — no duplicates, no new elements. Passing a single `elements.csv` file produced `com.archimatetool.csv.CSVParseException: Invalid relationship` (exit 0 still).
- **Expected outputs:** `[CSV] CSV Imported!` (or a parse exception on malformed input).
- **Failure conditions:** Unparseable CSV throws `CSVParseException`; exit remains 0.
- **Exit behaviour:** Exit 0 even when parsing fails — check output text.
- **Version:** 5.8.0 — verified.
- **Limitation:** CSV import cannot create new model content from scratch.

CSV columns (observed): `elements.csv` = ID, Type, Name, Documentation, Specialization; `properties.csv` = ID, Key, Value; `relations.csv` = ID, Type, Name, Documentation, Source, Target, Specialization.

## 6. Import from Open Exchange XML

- **Option:** `--xmlexchange.import <*.xml file>`
- **Purpose:** Import an Open Exchange XML file and set it as the current model.
- **Syntax:** `--xmlexchange.import /path/to/model.xml`
- **Preconditions:** Valid Open Exchange XML (ArchiMate 3.1 XSD); schema-validated on import (`Validating... Validated!`).
- **Required inputs:** XML file.
- **Expected outputs:** `[XML Exchange] XML Imported!`, preceded by `Validating... Validated!`.
- **Failure conditions:** Invalid XML fails validation (SAXParseException); exit still 0 — check output. Identity/propertyDefinitionRef constraints require referenced definitions to exist.
- **Element/relationship CREATION via this mechanism (verified headless):** A schema-valid Open Exchange XML containing a new element + relationship, inserted into a schema-valid export, imports into an empty model and **creates the new element and relationship with documentation and properties preserved** (new BusinessActor created with name, property value, and documentation all intact). This is the standards-based whole-model creation/modification mechanism. It is NOT incremental CRUD — it imports/replaces a whole model.
- **Pitfall — do NOT hand-craft minimal Open Exchange XML from scratch.** A minimal hand-written XML fails schema validation on identity/referential constraints: an undefined `propertyDefinitionRef` (e.g. `propid-1` with no matching `<propertyDefinition>` in `<propertyDefinitions>`) raises `cvc-identity-constraint.4.3`; a relationship whose `target`/`source` id does not exist is rejected. **Reliable method:** export a real model to Open Exchange XML (`--xmlexchange.export`), insert the new `<element>`/`<relationship>` into that schema-valid document (preserving `<propertyDefinitions>`, `xsi:schemaLocation`, and all id references), then import the modified XML into an empty model. This export→modify→import recipe is how element/relationship creation is achieved headlessly.
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified (round trip preserved 96 elements and model name; new-element creation verified).

## 7. Export to CSV

- **Option:** `--csv.export <path>` plus `--csv.exportDelimiter`, `--csv.exportEncoding`, `--csv.exportExcelCompatible`, `--csv.exportFilenamePrefix`, `--csv.exportStripNewLines`
- **Purpose:** Export the current model in CSV format.
- **Syntax:** `--csv.export /path/to/outdir`
- **Preconditions:** A current model must exist.
- **Required inputs:** Output directory path.
- **Optional inputs:** Delimiter (`,`, `;`, `\t`, default `,`); encoding (`UTF-8`, `UTF-8 BOM`, `ANSI`, default `UTF-8`); Excel compatible flag; filename prefix; strip newlines flag.
- **Expected outputs:** `[CSV] CSV Exported!` and a directory containing `elements.csv`, `properties.csv`, `relations.csv` (prefix applied to file names, lowercased: `prefixelements.csv`...).
- **Observed:** With `--csv.exportExcelCompatible --csv.exportEncoding "UTF-8 BOM"`: UTF-8 with BOM, CRLF line terminators.
- **Exit behaviour:** Exit 0 on success.

## 8. Export to Open Exchange XML

- **Option:** `--xmlexchange.export <path>` plus `--xmlexchange.exportFolders`, `--xmlexchange.exportLang`
- **Purpose:** Export the current model in Open Exchange XML format.
- **Syntax:** `--xmlexchange.export /path/to/out.xml`
- **Preconditions:** A current model must exist.
- **Required inputs:** Output file path.
- **Optional inputs:** `--xmlexchange.exportFolders` (export folder structure as `<organization>`); `--xmlexchange.exportLang <lang>` (two-letter code, e.g. `en`, produces `xml:lang="en"`).
- **Expected outputs:** `[XML Exchange] XML Exported!` + `Validating... Validated!`. Output is schema-validated Open Exchange XML with `xsi:schemaLocation` to the Open Group XSD.
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified.

## 9. HTML Reports

- **Option:** `--html.createReport <path>`
- **Purpose:** Generate an HTML report from the current model.
- **Syntax:** `--html.createReport /path/to/reportdir`
- **Preconditions:** A current model must exist.
- **Required inputs:** Output folder path.
- **Expected outputs:** `[HTMLReport] Report generated!` and a folder with `index.html`, `css/`, `js/`, `lib/`, `elements/`, `hints/`; one image per model view is generated (`Generating image for View N of M`).
- **Side effects:** Writes report files; console shows a non-fatal template notice (`no such template: /IGNORE_ERROR_document`) that does not prevent report generation.
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified (empty model and 96-element model; 9 view images rendered).

## 10. Jasper Reports

- **Option:** `--jasper.createReport <path>` plus `--jasper.filename`, `--jasper.title`, `--jasper.format`, `--jasper.locale`, `--jasper.template`, `--jasper.createReport`
- **Purpose:** Generate Jasper reports from the current model.
- **Syntax:** `--jasper.createReport /path/to/outdir --jasper.filename <name> --jasper.title <title>`
- **Preconditions:** A current model must exist. `--jasper.filename` and `--jasper.title` are required.
- **Required inputs:** Output path, report file name, report title.
- **Optional inputs:** Format (`PDF,HTML,RTF,PPT,ODT,DOCX`, default `PDF`); locale (`en_GB` style, default system locale); template `main.jrxml` (default: Customisable Report).
- **Expected outputs:** `[Jasper Reports] Reports Created!`. Output file is `<filename>.<format-lc>` — verified: `--jasper.filename report` + PDF → `report.pdf.pdf`; `--jasper.filename report` + HTML → `report.html`. Jasper renders view diagrams as PNG images inside the report.
- **Failure conditions:** Missing `--jasper.title`/`--jasper.filename` — required by the provider (not separately failure-tested).
- **Exit behaviour:** Exit 0 on success.
- **Version:** 5.8.0 — verified (PDF and HTML formats, `en_GB` locale).

## Not installed in this build

The official wiki also documents `Load & Clone Collaboration Model` (`modelrepository.cloneModel`, `.loadModel`, `.userName`, `.passFile`, `.identityFile`) and `Run an Archi Script File` (`script.runScript`). Neither appears in the installed `--help`, and no `modelrepository` or `script` options exist. Treat both as unavailable in this installation.