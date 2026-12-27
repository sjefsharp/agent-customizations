# Archi Native CLI — Authoritative Sources

| Source | URL | What it establishes for this skill |
|---|---|---|
| Official Archi website | https://www.archimatetool.com/ | Product identity: Archi is the official ArchiMate modeling application by archimatetool. |
| Official Archi CLI documentation (wiki) | https://github.com/archimatetool/archi/wiki/Archi-Command-Line-Interface | Basic invocation format (`Archi -application com.archimatetool.commandline.app -consoleLog -nosplash [options...]`), common options, full provider/option reference, provider execution priorities, current-model concept, headless Linux guidance (display/GTK, Xvfb). |
| Official Archi source code | https://github.com/archimatetool/archi | Provider implementation reference (e.g. `CentralScrutinizer`, `ImportCSVProvider`, `ExportCSVProvider`, `ExportXMLProvider`, `HTMLReportProvider`, `JasperReportProvider`) used to interpret observed behaviour where the wiki was silent. |
| Agent Skills specification | https://agentskills.io/specification | Skill structure (SKILL.md, references/, scripts/, assets/), progressive disclosure, metadata conventions used for this skill. |

## Version basis for this installation

The installed Archi application exposes no `--version` option (verified failure). Version 5.8.0 (build 202602181035) was established from the installed plugins and features, not from the CLI:

- `com.archimatetool.commandline_5.8.0.202602181035.jar`
- `com.archimatetool.editor.feature_5.8.0.202602181035`
- `com.archimatetool.editor_5.8.0.202602181035`

## Installed provider set (verified at runtime)

`--help` on the installed executable lists exactly 10 providers: Create Empty Model, Export to CSV, Export to Open Exchange XML, HTML Reports, Import an Archi Model, Import from CSV, Import from Open Exchange XML format, Jasper Reports, Load Model, Save Model. The wiki's additional providers (collaboration/modelrepository, scripting) are documented upstream but not installed here — see `SKILL.md` section 4 and `references/providers.md`.