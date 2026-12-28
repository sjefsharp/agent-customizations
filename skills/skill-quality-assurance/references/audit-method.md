# Audit method

This reference describes how to run a Skill Quality Assurance audit: the workflow shape,
the edit-mode map, separation-of-concerns guidance, and how to report blockers.

## Workflow shape (Trigger → Action → Expected Outcome → Verification)

- **Trigger:** a request to assess/review/promote/publish a skill, or a hook/evaluator
  needing a deterministic verdict.
- **Action:** resolve the exact candidate and effective roots; run the single checker;
  for edits, build the knowledge-preservation map first; for promotion, re-run on complete
  content with trusted versions; record findings, dispositions and the bound verdict.
- **Expected Outcome:** one result per mandatory rule, explicit N/A reasons, severity
  separation, content manifest, revision binding, and a clear list of what was not checked.
- **Verification:** re-run on the exact revision; compare manifest/revision/tool versions;
  confirm the self-test suite; for promotion confirm complete content and trusted files.

## Edit-mode map (before reorganizing a document)

When reducing or reorganizing a skill, map the existing content before editing:

| Map entity | What to capture | Reconciliation check |
|---|---|---|
| Requirements | normative statements, limits, prohibitions | each requirement still present or explicitly superseded |
| Procedures | commands, sequences, gates, failure handling | every procedure still valid; scripts syntax-check |
| Examples | fixtures, expected outputs, counterexamples | examples still match behavior; no stale counts |
| Constraints | environment, scope, security, approval rules | constraints preserved; no new unapproved assumptions |
| Evidence | versions, manifests, test counts, sources | numbers match the suites; provenance recorded |

Then move knowledge into meaningful references, reconcile links, and re-run coverage against
this map. Use SQ-R15 with `--edit-manifest` in edit mode; create mode reports N/A with a reason.

## Separation of concerns

- Package/tooling concerns (this skill): anatomy, metadata, references, structure, promotion.
- Domain semantics (`archimate`): ArchiMate elements/relationships/derivation/viewpoints.
- Tool operation (`archi`): Archi/jArchi execution and evidence.
- Elicitation/approval (`architecture-elicitation`): stakeholder knowledge and human decisions.

Do not let one owner assert another's conclusion. A structural pass is not semantic acceptance;
a successful tool run is not a semantic validation; a human approval is not automated verification.

## Requirements-engineering guidance

- State the requirement, the source/authority, the verification method, and the failure condition.
- Prefer observable, deterministic assertions for external behavior; use an explicit rubric only
  for semantic judgements, and record who applied it.
- Keep acceptance criteria stable; do not silently lower them. A skipped check is reported, not converted.
- Make missing/incomplete checks visible (exit 2, SQ-R17) rather than silent.

## Reporting a blocker

Report BLOCKER when an objective portable requirement or approved promotion condition fails.
Report MAJOR for Hermes-native requirements or material quality defects needing disposition.
Report MINOR/ADVISORY for guidance and observations. For every finding include evidence,
applicability, rationale, proposed improvement, verification, and the revision binding. If a
required check cannot run, report INCOMPLETE (exit 2) and stop promotion; do not infer a pass.

## Coverage and limitations

The checker covers structural/conformance rules and a documented security pattern set. It does
not execute skill code, validate ArchiMate semantics, or prove semantic quality. Token figures
are estimates; line counts use the stated convention. Guidance limits are advisory for the first
pilot. See `rule-catalogue.md` for per-rule scope, authority and boundary tests.