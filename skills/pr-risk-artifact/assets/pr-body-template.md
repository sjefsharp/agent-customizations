# {{TITLE}}

**Status:** {{STATUS}} · **Risk:** {{VERDICT_LABEL}} · **Head:** `{{HEAD_SHA_SHORT}}` · **Generated:** {{GENERATED_AT}}

## Summary

{{SUMMARY}}

## Risk at a glance

| Signal | Value | Reading |
| --- | --- | --- |
| Failure chance | {{FAILURE_CHANCE}}% | {{FAILURE_READING}} |
| Potential damage | {{POTENTIAL_DAMAGE}} pts | {{DAMAGE_READING}} |
| Overall risk index | {{OVERALL_RISK_INDEX}}% | {{OVERALL_READING}} |
| Verdict | {{VERDICT_LABEL}} | {{REQUIRED_APPROVALS}} approvals required |
| Freshness | {{FRESHNESS_STATUS}} | `{{FRESHNESS_SHA}}` |

## Architectural impact

{{ARCHITECTURE}}

## Acceptance criteria

{{AC_CHECKLIST}}

## Machine-readable manifest

```pr-risk-json
{{MANIFEST_JSON}}
```

## Review guidance

{{REVIEW_NOTES}}

## Rollout, rollback, and observability

{{ROLLOUT}}

## Update policy

Run `{{UPDATE_COMMAND}}` after every push. If the manifest reports `stale: true` or the head SHA differs from the current PR head, regenerate before relying on this body. The manifest is authoritative; the checklist is generated from it.
