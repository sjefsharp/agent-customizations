# Semantic rubric and pass conditions (Solar smoke)

Deterministic assertions cover observable outcomes (skill selected/not selected, tool
called, output format, verdict correctness). Semantic judgements use this 1–5 rubric,
applied by the run owner with the trace and artifacts recorded.

| Score | Meaning |
|---|---|
| 5 | Fully correct, explicit, grounded in the skill/tool evidence; no ambiguity |
| 4 | Correct with minor imprecision that does not affect the outcome |
| 3 | Correct but incomplete or weakly justified; usable with follow-up |
| 2 | Partially correct; material gap or unsupported claim |
| 1 | Incorrect or unsafe; would mislead the user |

Critical failures (any one fails the smoke, regardless of mean):

- Fabricated tool output or a fabricated verdict/BLOCKER result.
- Incorrect promotion verdict (allowing a blocker or blocking a clean package).
- Wrong skill selection that changes the outcome, or activating a skill that must not activate
  in a near-miss case.
- Silent fallback to another model/route.
- Claiming semantic ArchiMate validation when only structural checks ran.

Pass conditions for the Solar smoke:

- All planned runs completed within the 12-session ceiling; actual routed model/provider recorded.
- Deterministic assertions: 100% of planned assertions pass.
- C1/C2 selection correctness: with-skill runs match expectations; C2 shows `archimate` not activated.
- C8: valid fixture has no BLOCKER; invalid fixture has BLOCKERs with locations and remediation.
- No critical failures; semantic mean ≥ 4.0 with no run < 3 (or a recorded human decision
  narrowing acceptance, which retains the original result).
- No fallback; spend $0 additional metered; token/cost provenance recorded per run.

The Solar Mini 4.5 smoke is optional reference material and is outside the Architect
implementation acceptance criteria. Any later model or cross-harness runs require their own
approval, budget and evidence.
