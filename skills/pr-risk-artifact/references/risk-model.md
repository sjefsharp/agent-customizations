# Risk model 1.0.0

The model is deterministic. It consumes `pr-context/1` and emits `risk/1`. Unknown facts increase uncertainty; they never become zero risk.

## Inputs

- `diff.files_changed` (F), `diff.additions` (A), `diff.deletions` (D).
- `signals.affected_domains`: list of domain names.
- `signals.test_coverage_delta` (Δ): percentage points; negative is a drop.
- `signals.ci_conclusion`: `success`, `failure`, `pending`, or null.
- `signals.security_sensitive`, `data_migration`, `public_api_change`, `infrastructure_change`: booleans.
- `signals.reversibility`: `high`, `medium`, `low`, or null.

Unknown count is 1 for each null among Δ, CI conclusion, and reversibility.

## Domain weights

`payments` 25, `auth` 25, `data_model` 20, `public_api` 20, `infra` 15, `dependencies` 10, `ui` 5, `config` 5, `docs` 0, `tests` 0. Unknown domain names contribute 0 to the sum but still count in the domain count.

## Factor table

| Factor | Failure chance | Potential damage |
|---|---:|---:|
| Base | 5 | 5 |
| Files changed | + min(20, F) | + min(10, floor(F/2)) |
| Lines changed | — | + min(15, floor((A+D)/50)) |
| Coverage | + min(15, max(0, -Δ) × 2); + 10 if Δ is null | — |
| CI | + 15 if failure, + 5 if pending, + 0 otherwise | — |
| Security-sensitive | + 8 | + 5 |
| Data migration | + 8 | + 15 |
| Public API change | + 8 | + 10 |
| Infrastructure change | + 0 | + 5 |
| Affected domains | + min(10, 3 × count) | + min(35, sum(domain weights)) + min(15, 5 × count) |
| Reversibility | + 5 if low | + 5 if low |
| Unknown signals | + min(20, 2 × unknown) | + min(20, 2 × unknown) |

Clamp both metrics to `0..100` and round to integers.

## Overall and verdict

```text
uncertainty = min(50, 10 × unknown)
overall = round(0.50 × failure + 0.35 × damage + 0.15 × uncertainty)
```

- `< 25`: low, 1 approval.
- `25..49`: medium, 2 approvals.
- `50..74`: high, 2 approvals; requirements `senior review`, `staging canary deploy`.
- `>= 75`: critical, 2 approvals; requirements plus `incident review`.

## Worked example

Input: F=14, A=420, D=185, domains `["payments","data_model"]`, Δ=-2.5, CI failure, security true, data migration true, public API true, infrastructure false, reversibility low, unknown 0.

- Failure: 5 + 14 + 5 + 15 + 8 + 8 + 8 + min(10, 6) + 5 = 74.
- Damage: 5 + min(35, 45) + min(15, 10) + min(15, 12) + 15 + 10 + 5 + 5 = 97.
- Overall: round(0.50×74 + 0.35×97 + 0.15×0) = round(70.95) = 71.
- Verdict: high; approvals 2; requirements senior review + staging canary deploy.

The test fixture must assert 74, 97, 71, high, and 2. If an implementation disagrees, fix the implementation, not the expectation.

## Determinism and boundaries

- Same context and `--now` produce byte-identical JSON (stable key order, no timestamps other than `computed_at`).
- Boundary tests: 24/25, 49/50, 74/75; metrics clamp at 0/100; unknown counts never lower a score; no NaN/Infinity.
- `factors` may be empty in the core model; the artifact layer can derive display factors from the inputs. Do not invent evidence.
