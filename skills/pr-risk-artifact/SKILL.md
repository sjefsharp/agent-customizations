---
name: pr-risk-artifact
description: "Use when creating a PR Body and HTML risk artifact."
license: MIT
compatibility: "Verified on Linux. Report generation uses Python 3. GitHub operations require the gh CLI."
metadata:
  version: "0.1.0"
  author: "Hermes Agent"
  tags: "pull-request, risk, pr-body, html-report, validation"
---

# `pr-risk-artifact` — PR Body & Risk Artifact

`pr-risk-artifact` turns a pull request into two deterministic deliverables: a machine-readable Markdown PR Body with an acceptance-criteria checklist, and a self-contained HTML PR Artifact with speedometer/odometer risk gauges and a change-fitting architecture diagram. The body and artifact are derived outputs from the same facts and risk model; neither is an independent source of truth.

## Table of Contents

- [When to Use](#when-to-use)
- [Do not activate](#do-not-activate)
- [Deliverables](#deliverables)
- [Workflow](#workflow)
- [Templates and assets](#templates-and-assets)
- [Scripts](#scripts)
- [Schemas and risk model](#schemas-and-risk-model)
- [Freshness and staleness](#freshness-and-staleness)
- [Safety and boundaries](#safety-and-boundaries)
- [Verification](#verification)
- [Non-goals](#non-goals)

## When to Use

Activate when the task involves any of:

- Creating, updating, reviewing, or publishing a PR risk report for a pull request.
- Generating a PR Body with a checklist of acceptance criteria that can be checked deterministically.
- Generating an HTML artifact that visualizes risk with gauges and an architecture diagram.
- Detecting that a PR artifact or PR Body is stale after the branch head moves.
- Auditing a PR report for schema consistency, manifest/checklist drift, or freshness.

## Do not activate

Do not activate for general GitHub operations, generic code writing, architecture modeling without a PR risk report, or publishing without a specific PR and explicit approval. Those have their own skills/tools. This skill does not decide merge readiness; it reports risk and evidence.

## Deliverables

- pr-body.md: a Markdown PR Body with one machine-readable `pr-risk-json` manifest and a generated acceptance-criteria checklist.
- pr-artifact.html: a self-contained HTML report with three risk gauges, a data table, a factors list, an acceptance summary, a diagram, a freshness banner, and an embedded `pr-artifact/1` manifest.
- pr-context.json, risk.json, and optional diagram.json: deterministic inputs. They are derived artifacts, not authoritative human decisions.

## Workflow

1. **Collect facts.** Use `scripts/collect_pr_context.py` from git and, when available, `gh` for PR/CI metadata. Missing facts become `null` and a warning; they are never treated as zero risk.
2. **Score risk.** Use `scripts/risk_model.py` with fixed weights, caps, thresholds, and an explicit uncertainty term. The model is deterministic; inputs are declared facts, not model guesses.
3. **Create the PR Body.** Use `scripts/pr_body.py create` with the risk JSON and an acceptance-criteria input. The body contains exactly one `pr-risk-json` fence and a checklist generated from that manifest.
4. **Create the PR Artifact.** Use `scripts/pr_artifact.py create` with the risk JSON and a diagram. The HTML embeds its manifest and renders the diagram, gauges, factors, acceptance summary, and freshness banner.
5. **Test both outputs.** Use `scripts/pr_body.py test` and `scripts/pr_artifact.py test` to validate schemas, checklist/manifest sync, gauge values, diagram presence, self-containment, and freshness. `scripts/rebuild_pr_report.py` runs the full pipeline and reports drift.
6. **Publish only with approval.** Use `scripts/publish_pr_report.py` only after explicit approval. It preflights `gh`, refuses stale artifacts by default, and is the only script that mutates the PR.

## Templates and assets

- `assets/pr-body-template.md` — PR Body sections, placeholders, and the `pr-risk-json` fence.
- `assets/pr-artifact-template.html` — self-contained HTML shell with gauge markup, diagram slot, manifest script, freshness banner, and responsive/print rules.

See the templates for the exact placeholders. The diagram is generated from `diagram/1` JSON; there are no separate diagram assets.

## Scripts

Run from the skill root. All scripts use the Python standard library only. Exit codes: `0` success/pass, `1` check failed or required freshness/drift condition not met, `2` invalid input or internal error.

| Script | Purpose | Key commands |
|---|---|---|
| `scripts/collect_pr_context.py` | Read git/gh facts into `pr-context/1` | `--repo owner/repo --pr 418 --out pr-context.json`; `--git-dir . --base origin/main --head HEAD --no-gh` |
| `scripts/manifest_common.py` | Shared criteria normalization and timestamp helper | imported by `scripts/pr_body.py` and `scripts/pr_artifact.py`; no CLI |
| `scripts/cli_safety.py` | Shared path/ref/SHA validators used by the report scripts | imported by the scripts; no CLI |
| `scripts/risk_model.py` | Score `risk/1` with fixed rules | `--context pr-context.json --out risk.json --now ...` |
| `scripts/pr_body.py` | Create/read/update/delete/test the PR Body | `create`, `read`, `update --set AC-01.status=passed`, `test --run-checks`, `delete --yes` |
| `scripts/pr_artifact.py` | Create/read/update/delete/test the HTML Artifact | `create`, `read`, `update`, `test --head-sha ...`, `delete --yes` |
| `scripts/rebuild_pr_report.py` | Orchestrate collect → risk → body → artifact | `--pr 418 --body pr-body.md --artifact pr-artifact.html --check-only` |
| `scripts/publish_pr_report.py` | Guarded GitHub publishing | `--dry-run`; `--confirm-publish` for real mutation |

`scripts/pr_body.py test` is dry-run by default; add `--run-checks` to execute acceptance commands. `scripts/pr_artifact.py test` compares SVG values to the manifest, requires a non-empty diagram, rejects external resources, and checks freshness. `scripts/publish_pr_report.py` requires `--confirm-publish` and refuses stale artifacts unless `--force-stale`.

## Schemas and risk model

- `pr-context/1`: facts, diff stats, signals, warnings. Missing optional facts are `null`.
- `risk/1`: three metrics, verdict, requirements, factors, and a diagram summary. The model version is `1.0.0`.
- `pr-body/1`: the manifest embedded in the body. Exactly one `pr-risk-json` fence; AC IDs match `^AC-[0-9]{2}$`; statuses are `pending`, `passed`, `failed`, `blocked`, `manual`.
- `pr-artifact/1`: the manifest embedded in the HTML. Gauge values must equal the risk metrics.
- `diagram/1`: `flow`, `sequence`, or `before-after` with nodes/edges and `change` labels.

The risk model uses fixed weights and caps: failure chance and potential damage are clamped to `0..100`; overall is `round(0.50 × failure + 0.35 × damage + 0.15 × uncertainty)`, with uncertainty `min(50, 10 × unknown)`. Verdicts are `<25` low, `25..49` medium, `50..74` high, `>=75` critical. See `references/risk-model.md` for the full factor table and worked example, `references/body-schema.md` for the manifest contract, and `references/artifact-spec.md` for the HTML layout and manifest.

## Freshness and staleness

A report is bound to a `head_sha`. It is `fresh` when that SHA equals the current PR/head, `stale` when it differs, and `unknown` when no current SHA is available. Staleness is a commit mismatch, not a age threshold. The artifact shows a freshness banner; `scripts/pr_artifact.py test` exits `1` for stale/unknown when a current SHA is supplied or `--require-fresh` is used. `scripts/publish_pr_report.py` refuses stale artifacts by default. After every push, rerun the rebuild and republish; do not rely on an old artifact.

## Safety and boundaries

- Scripts are stdlib-only and deterministic; no network except optional `gh` enrichment/publishing.
- `scripts/pr_body.py test` does not execute acceptance commands unless `--run-checks` is passed. Commands run with a timeout and their output is redacted and hashed; evidence stores a short redacted summary, not secrets.
- The HTML is self-contained: no remote fonts, scripts, images, or stylesheets. Links are allowed; loaded resources are not.
- Do not edit the body/artifact by hand if the manifest/checklist or SVG values must stay consistent. Use the scripts; `update` preserves human prose outside the managed regions.
- `scripts/publish_pr_report.py` is the only GitHub-mutating script and requires `--confirm-publish`. It never publishes without explicit approval.
- Source files contain no added comments or docstrings; put explanations in Markdown.

## Verification

Run the suite and audits from the skill root:

```text
python3 -B -m unittest discover -s tests -v
```

Run the external skill-quality-assurance checker from its own package with
`--skill . --format json --evals evals.yaml --fail-on any`. The checker is not
part of this package.

The QA checker is an external tool, not part of the skill. A structural PASS is not proof of semantic correctness; the unittest suite and end-to-end fixtures provide behavioral evidence. Also run a clean-room copy under the real skill name and compare QA JSON for byte identity.

## Non-goals

This skill does not merge PRs, approve reviews, fix code, replace CI, or guarantee that a low-risk score means safe. It does not interpret ArchiMate or other architecture semantics. It does not publish without explicit approval, and it does not use network access in its core deterministic paths.
