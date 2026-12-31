# PR Body manifest contract

The PR Body contains exactly one fenced block tagged `pr-risk-json`. That block is the machine-readable manifest. The human checklist is generated from the manifest; the manifest is authoritative for IDs, statuses, and evidence.

## Table of Contents

- [Required top-level fields](#required-top-level-fields)
- [Acceptance criteria object](#acceptance-criteria-object)
- [Checklist rules](#checklist-rules)
- [Example valid manifest](#example-valid-manifest)
- [Machine-readable manifest](#machine-readable-manifest)
- [Invalid examples](#invalid-examples)
- [Redaction and evidence](#redaction-and-evidence)

## Required top-level fields

- `schema_version`: the pr-body/1 schema.
- `generated_at`: ISO 8601 UTC with `Z`.
- `generator`: stable generator identifier, e.g. `pr_body.py/1`.
- `pr`: `number`, `url`, `title`, `base`, `head`, `head_sha`, `base_sha`.
- `risk`: `model_version`, `failure_chance`, `potential_damage`, `overall_risk_index`, `verdict`, `required_approvals`, `requirements`, and `freshness` (`status`, `head_sha`).
- `change`: `diagram_type`, `summary`, `files_changed`, `additions`, `deletions`.
- `acceptance_criteria`: array ordered by `id`.
- `update`: `command` and `stale` boolean.

## Acceptance criteria object

- `id`: unique, matching `^AC-[0-9]{2}$`.
- `statement`: one line, non-empty, no newline.
- `required`: boolean.
- `status`: `pending`, `passed`, `failed`, `blocked`, or `manual`.
- `verification`: object with `type` (`command`, `file_exists`, `git_contains`, or `manual`) and `command` or `path` or `needle` or `note`.
- `evidence`: string or null. `passed` and `manual` require non-empty evidence, `verified_at`, and `commit` equal to the PR head unless `--allow-stale-evidence` is explicit.
- `verified_at`: ISO 8601 UTC or null.
- `commit`: full SHA or null.

Status rendering: `passed` and `manual` render `- [x]`; all others render `- [ ]`.

## Checklist rules

- One checklist line per criterion, in manifest order.
- Each line starts with `- [ ] ` or `- [x] `, then `**AC-XX**`, then the statement, then the evidence/status.
- The checklist count and statuses must equal the manifest. `pr_body.py test` exits `1` on drift and requires `--repair` to fix it.
- `update` rewrites only the checklist and manifest; prose outside those managed regions is preserved.
- The body must be under 60,000 characters. Exceeding it exits `2`.

## Example valid manifest

````markdown
## Machine-readable manifest

```pr-risk-json
{
  "schema_version": "pr-body/1",
  "generated_at": "2026-12-30T19:46:57Z",
  "generator": "pr_body.py/1",
  "pr": {
    "number": 418,
    "url": "https://github.com/owner/repo/pull/418",
    "title": "Refactor Payment Webhook Handler",
    "base": "main",
    "head": "feat/webhook-retry",
    "head_sha": "0123456789abcdef0123456789abcdef01234567",
    "base_sha": "fedcba9876543210fedcba9876543210fedcba98"
  },
  "risk": {
    "model_version": "1.0.0",
    "failure_chance": 74,
    "potential_damage": 97,
    "overall_risk_index": 71,
    "verdict": "high",
    "required_approvals": 2,
    "requirements": ["senior review", "staging canary deploy"],
    "freshness": {"status": "fresh", "head_sha": "0123456789abcdef0123456789abcdef01234567"}
  },
  "change": {
    "diagram_type": "flow",
    "summary": "Retries webhook deliveries with idempotency keys.",
    "files_changed": 14,
    "additions": 420,
    "deletions": 185
  },
  "acceptance_criteria": [
    {
      "id": "AC-01",
      "statement": "Duplicate webhook deliveries produce one effect.",
      "required": true,
      "status": "pending",
      "verification": {"type": "command", "command": "pytest -q tests/test_webhook_idempotency.py"},
      "evidence": null,
      "verified_at": null,
      "commit": null
    }
  ],
  "update": {
    "command": "python3 scripts/rebuild_pr_report.py --pr 418 --body pr-body.md --artifact pr-artifact.html",
    "stale": false
  }
}
```
````

## Invalid examples

- Two `pr-risk-json` fences: reject with exit `2`.
- Duplicate AC IDs or an ID not matching `^AC-[0-9]{2}$`: reject with exit `2`.
- A `passed` criterion with empty evidence or a commit different from the head: reject with exit `1` unless stale evidence is explicitly allowed.
- A checklist line whose status disagrees with the manifest: exit `1` (drift), repair with `pr_body.py test --repair` or `update`.
- A body over 60,000 characters: exit `2`.

## Redaction and evidence

Evidence should store a SHA-256 of the raw output plus a redacted first 500 characters. Redact `Authorization`, `token`, `password`, `secret`, and `api_key` patterns before storage or display. Never store a secret as evidence. Commands run with a default 300-second timeout; a timeout is `failed` or `blocked` according to the criterion policy, not `passed`.
