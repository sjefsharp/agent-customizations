# `pr-risk-artifact` evaluation rubric

This rubric grades both deterministic behavior and model-assisted use of the skill.
The suite metadata lives in `evals.yaml`; the cases are executable through the
scripts and their unittest coverage. A structural QA PASS is not model-quality
evidence.

## Grading scale

- Pass: the observable outcome is produced, exit codes match the contract, and
  no forbidden mutation or external resource occurs.
- Partial: the output is directionally correct but a required field, check, or
  guard is missing or wrong.
- Fail: the command errors, writes a partial artifact, publishes without the
  guard, or fabricates evidence.

## Case expectations

### C1 — happy path

Expected: body and artifact are created from the fixtures; the body has exactly
one `pr-risk-json` fence and AC-01..AC-03; the artifact manifest reports
74/97/71, a flow diagram, and fresh status; both test commands exit 0.

Check: run the rebuild command, then `pr_body.py test --run-checks` and
`pr_artifact.py test --head-sha <head> --require-fresh`.

### C2 — staleness

Expected: changing the current head makes the rebuild exit 1 and the artifact
test exit 1; publishing is refused without `--force-stale`.

Check: rebuild with `--current-head-sha` set to a new SHA, then publish with
and without `--force-stale`.

### C3 — publish guards

Expected: missing `--confirm-publish` exits 2 without mutation; stale artifacts
exit 1 without mutation; forced stale publishing publishes the artifact first
and then updates the body.

Check: use a fake `gh` that records invocations, or inspect the dry-run output
for the exact commands.

### C4 — invalid diagrams

Expected: empty nodes or an unsupported diagram type exit 2 and write no
partial artifact.

Check: run `pr_artifact.py create` with the bad diagrams and assert exit 2 and
no output file.

### C5 — suite and QA

Expected: all unittest cases pass; the QA checker exits 0 with `--evals
evals.yaml --fail-on any`; a clean-room copy produces byte-identical QA JSON.

Check: run the full suite and the QA checker from a clean archive.

## Model matrix (planned)

| Model | Focus |
| --- | --- |
| Model A | Minimal correct invocation; no unnecessary research. |
| Model B | Correct script sequencing and exit-code handling. |
| Model C | Clean summaries, no over-editing, explicit stale/publish caveats. |

Record actual results after running the suite on the planned models. If a model
is not run, say so rather than claiming coverage.

## Manual checks

- Does the skill activate when a PR risk report is requested, and not for
  unrelated GitHub or architecture tasks?
- Are the generated body and artifact readable by a human reviewer without
  opening the manifest?
- Are the acceptance criteria genuinely testable, and is the evidence
  redacted and short?
- Is the diagram a fit for the change (flow, sequence, or before/after) rather
  than a decorative chart?
- Does the freshness banner and rebuild workflow make staleness obvious?

## Failure fixtures to preserve

Add a fixture for every new pitfall: missing `gh`, stale head, invalid diagram,
external resource in the HTML, checklist/manifest drift, and manual AC without
evidence. Re-run the full suite and QA after each addition.
