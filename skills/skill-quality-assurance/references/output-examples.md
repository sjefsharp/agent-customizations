# Output examples

The JSON report is canonical. Text output is a human-readable summary and may omit per-case detail.

## Pass

```text
[pass:S01] SKILL.md  description_chars=361
[pass:S02] SKILL.md  physical_lines=201 limit=500 estimated_tokens=3325 limit=5000
[pass:S03] SKILL.md  lines=201 toc_start=16 entries=12 h2=12
[pass:S04] SKILL.md  checked=7
[pass:S06] scripts  script_count=1
[pass:S07] scripts
[pass:S08] references reference_count=2
[not_applicable:S09] evals  evals_not_supplied
[pass:S05] self-test  cases=31 failed=0 details=[]
```

Failures include a rule, severity, location, evidence, rationale, remediation, and verification. Example:

```text
[FAIL:MAJOR] S04 SKILL.md
  evidence: checked=7 unresolved=['scripts/missing.py']
  rationale: Required relative references and documented commands must resolve within the skill package.
  remediation: Create the referenced file or correct the path, then re-run.
  verification: Re-run; expect S04 pass.
```

## JSON shape

```json
{
  "schema_version": "skill-md-validation/2",
  "validator_version": "2.2.0",
  "root_name": "fixture-skill",
  "results": [
    {
      "rule": "S04",
      "severity": "MAJOR",
      "status": "fail",
      "applicable": true,
      "location": "SKILL.md",
      "evidence": "checked=7 unresolved=['scripts/missing.py']",
      "rationale": "Required relative references and documented commands must resolve within the skill package.",
      "remediation": "Create the referenced file or correct the path, then re-run.",
      "verification": "Re-run; expect S04 pass."
    }
  ],
  "summary": {
    "total": 1,
    "pass": 0,
    "fail": 1,
    "error": 0,
    "warn": 0,
    "not_applicable": 0,
    "blockers": 0,
    "majors": 1,
    "minors": 0,
    "advisories": 0
  },
  "ok": false,
  "exit_code": 3
}
```

Use `--include-root` only for debugging; it adds a non-portable absolute `root` and makes output non-deterministic across machines.