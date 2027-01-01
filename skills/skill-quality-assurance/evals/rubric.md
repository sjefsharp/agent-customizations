# Evaluation rubric and model matrix

This skill ships an 8-case evaluation suite in `evals.yaml` with three provider-neutral model labels (`model-a`, `model-b`, `model-c`). The suite is the project-readable form of the evaluation structure described in the Agent Skills best-practices page: `skills`, `query`, `files`, and `expected_behavior` per case.

## What the suite covers

- S01: XML/reserved/vague/trigger frontmatter defects.
- S02: line/token limits (covered by the 31-case self-test).
- S03: TOC completeness, plain entries, duplicate headings, long reference files.
- S04: Windows/absolute/home paths, broken relative references, fenced commands, symlink escapes.
- S05: the self-test boundary suite (31 cases).
- S06: generic script/function naming.
- S07: unreferenced scripts and non-portable command paths.
- S08: nested references, unlinked depth-1 references, cross-reference links.
- S09: optional eval case/model coverage.
- Clean-room/no-write and determinism for the QA skill itself.

## Grading a run

For each case, record:

- `rule` and `severity` expected vs observed.
- `status` (pass/fail/warn/not_applicable/error) and exit code.
- Evidence/location/remediation/verification, not just a pass/fail label.
- False positives (a valid skill marked fail) and false negatives (a defect missed).
- Whether the fix is behavior-preserving and scoped to the target.

A run is acceptable only when every case matches its expected rule/status and no new false positives/negatives appear. If a case is ambiguous, record why and add a fixture or refine the rubric; do not silently lower the expectation.

## Model matrix

| Model | Role | What to check | Run status |
|---|---|---|---|
| Model A | fast, economical | Enough guidance; no unnecessary steps; triggers correctly | Run before publication; record result |
| Model B | balanced | Clear, efficient instructions; correct rule mapping | Run before publication; record result |
| Model C | powerful reasoning | Avoids over-explaining; applies structure without unnecessary detail | Run before publication; record result |

If a model is not a planned target, record why and do not claim it was tested. Model-specific results are manual/LLM evidence; they are not a deterministic gate. The deterministic suite remains the structural gate.

## Real usage and team feedback

- Run the suite on representative real tasks, not only synthetic fixtures.
- Observe whether the agent finds the right files, follows the documented workflow, and applies rules without unnecessary exploration.
- Ask teammates whether the skill activates when expected, instructions are clear, and something is missing; incorporate feedback in a scoped change.
- Record real-usage and team-feedback findings in this rubric or the task's review evidence.

## Refine from execution traces

Read traces, not only final outputs. Look for:

- Unexpected exploration paths or missed connections.
- Overreliance on one section or ignored bundled files.
- False positives/negatives in the validator or rubric.
- Steps that can be cut because the agent already handles them.

Add a fixture or rubric row for every new pitfall, feed all results (not just failures) back into the suite, and re-run until the suite and clean-room/determinism checks stay green.