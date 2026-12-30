# HTML artifact spec

The artifact is a single self-contained HTML file. It has no external fonts, scripts, images, or stylesheets. Links to the PR/CI are allowed; loaded resources are not.

## Layout

1. Header: title, PR link, branch, base/head, short and full head SHA, generated_at, and a freshness banner (`fresh`, `stale`, or `unknown`).
2. Verdict pill: level and label, required approvals, and required actions.
3. Three gauge cards: Failure Chance (percent), Potential Damage (points), and Overall Risk Index (percent). Each has an odometer-style digit strip and a needle, plus a row in the metrics data table.
4. Why this risk: up to five factors with ID, metric, impact, and evidence.
5. Architectural change: the diagram generated from `diagram/1`, a diagram note, and a changed-files/components summary.
6. Acceptance evidence: counts by status, required/total, and a short list of failed/blocked/manual criteria.
7. Review guidance: unknowns, manual checks, rollback/observability notes.
8. Footer: schema version, model version, generator, commit, generated_at, and a "How to read this" details block defining the metrics and stating that damage points are relative, not monetary.

## Gauge semantics

- Failure Chance: estimated chance the change fails, 0–100%.
- Potential Damage: impact if it fails, 0–100 relative points, not money.
- Overall Risk Index: weighted deterministic score, 0–100%.
- Gauge arcs: green low, yellow medium, red high/critical. The needle angle is `value × 1.8 − 90` degrees.
- Odometer digit translation is `−22 × digit`; the strip contains ten digits spaced 22px apart.

## Static correctness and motion

The rendered page must show the final values without relying on animation. Set the needle group's `transform` attribute to `rotate(angle 150 135)` and each digit `<use>` to `translate(0, -22*digit)` (or the equivalent final transform). CSS animation is allowed only inside `@media (prefers-reduced-motion: no-preference)`; its final state must equal the static transform. With reduced motion or CSS disabled, the attributes must still show the correct value. Each gauge SVG has `role="img"` and a `<title>`; the data table is the accessible equivalent.

## Manifest injection

The HTML contains:

```html
<script type="application/json" id="pr-risk-manifest">{{JSON_WITH_<_ESCAPED}}</script>
```

Serialize JSON and escape `<`, `>`, and `&` as `\u003c`, `\u003e`, and `\u0026` so the document cannot break out of the script tag. The extractor reads the script text, parses JSON, and rejects missing/duplicate manifests. The manifest mirrors `pr-body/1` plus `artifact` metadata and a diagram summary. The three SVG values must equal `risk.failure_chance`, `risk.potential_damage`, and `risk.overall_risk_index`.

## Diagram types

- `flow`: component/request path; nodes are components/boundaries, edges are flows. Highlight changed nodes/edges.
- `sequence`: participants and messages over time; new/changed messages are emphasized, removed messages are dashed.
- `before-after`: two columns of the same components/states with a center comparison arrow.

Limits: flow/before-after ≤12 nodes and 20 edges; sequence ≤8 participants and 24 messages. Exceeding a limit exits `2` rather than clipping. Labels are XML-escaped; IDs are unique and sanitized. `change` is `unchanged`, `modified`, `added`, or `removed`; colors are neutral, accent, green, and red respectively.

## Freshness

The banner is `fresh` when the manifest `head_sha` equals the current SHA, `stale` when it differs, and `unknown` when no current SHA is supplied. `pr_artifact.py test` exits `1` for stale/unknown when a current SHA is supplied or `--require-fresh` is used. Without evidence, freshness is unknown and the report says so; it never claims fresh.

## Self-check matrix

`pr_artifact.py test` must verify: one manifest; valid JSON; gauge/manifest equality; non-empty diagram slot; known diagram type; no external loaded resources; banner/text consistency; required IDs; and freshness state. Exit `0` pass, `1` stale/mismatch/drift, `2` invalid input/HTML/manifest/diagram.
