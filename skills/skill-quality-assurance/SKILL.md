---
name: skill-quality-assurance
description: Assess skills for quality, conformance, promotion readiness.
version: 0.1.0
author: Architect profile (Hermes)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [skill-quality, qa, promotion, conformance, audit]
    related_skills: [archi, archimate, architecture-elicitation]
---

# Skill Quality Assurance

`skill-quality-assurance` is a reusable, model-independent capability for auditing
skills before they enter an approved library. It produces findings with evidence,
applicability, rationale, a proposed improvement and a verification step, and it
binds any verdict to an exact content revision, checker version and policy version.
It does not edit approved skills and does not replace domain semantics owned by
other skills.

## Table of Contents

- [1. When to Use](#1-when-to-use)
- [2. Do not activate](#2-do-not-activate)
- [3. Responsibility and boundaries](#3-responsibility-and-boundaries)
- [4. Assessment domains](#4-assessment-domains)
- [5. Workflow: Trigger → Action → Expected Outcome → Verification](#5-workflow-trigger--action--expected-outcome--verification)
- [6. Finding format](#6-finding-format)
- [7. Deterministic checker and exit codes](#7-deterministic-checker-and-exit-codes)
- [8. Promotion, publication and trusted versions](#8-promotion-publication-and-trusted-versions)
- [9. Hook integration and enforcement coverage](#9-hook-integration-and-enforcement-coverage)
- [10. Limitations, non-goals and sources](#10-limitations-non-goals-and-sources)

## 1. When to Use

Use this skill when:

- A new skill is drafted, imported, refined or re-organized, and its package must be
  assessed before use or promotion.
- A skill needs a conformance and quality review independent of its domain subject.
- A promotion, publication or published-view refresh needs a deterministic verdict
  bound to a revision.
- A hook, CI job or evaluator needs one documented assessment entry point.
- A reviewer needs to distinguish portable conformance, Hermes extension requirements,
  guidance limits and semantic/judgement calls.

Typical triggers: "audit this skill", "is this skill ready to promote?", "check this
package against the QA policy", "prepare a promotion verdict", "review this refinement".

## 2. Do not activate

Do not activate this skill when:

- The task is to operate Archi, run a model, or perform ArchiMate semantic
  validation — `archi` and `archimate` own those, and this skill must not duplicate
  or override them.
- The task is stakeholder elicitation or approval — `architecture-elicitation` owns it.
- The task is to edit an approved production skill without a separate scoped change
  and owner approval; this skill assesses, it does not silently modify.
- The task is a one-off question that a single read of the file answers; use the
  lighter read-only path and record why no full assessment was needed.

## 3. Responsibility and boundaries

| Concern | This skill | Owner |
|---|---|---|
| Package anatomy, metadata, references, structure | Assesses deterministically | `skill-quality-assurance` |
| Portable vs Hermes extension fields | Separates and reports | `skill-quality-assurance` |
| ArchiMate semantics, relationship validity, model validation | Does not assess | `archimate` |
| Archi CLI/jArchi operation and tool evidence | Does not assess | `archi` |
| Stakeholder elicitation and human approval | Does not assess | `architecture-elicitation` |
| Promotion execution and publication | Binds and reports; a human or controlled automation executes | Owner / controlled pipeline |

The skill is a reviewer and gatekeeper, not an author of record. It preserves the
behavior and evidence of the skills it audits.

## 4. Assessment domains

Each domain is reported separately so a structural pass is never read as semantic
acceptance:

1. **Anatomy and metadata** — valid frontmatter, portable name/directory match,
   required and optional fields, Hermes extension isolation.
2. **Activation** — positive triggers, anti-triggers, responsibility separation,
   granularity and collisions.
3. **Composability** — shadowing across effective roots, overlap, ambiguous names.
4. **Progressive disclosure** — body size, TOC navigability, reference navigation,
   context cost (estimates labeled as estimates).
5. **Clarity and testability** — actionable findings, verifiable procedures,
   boundary cases, no unsupported claims.
6. **Discretion and portability** — appropriate specificity, package-relative
   references, no path escapes or machine-specific dependencies.
7. **Knowledge preservation** — edit-mode mapping of requirements, procedures,
   examples, constraints and evidence before reorganization.
8. **Maintainability and traceability** — source traceability, dependency
   justification, script syntax, stable revisions.
9. **Security and dependency justification** — credential/remote-pipe patterns within
   a documented scope, bundled dependencies referenced and justified.
10. **Promotion integrity** — exact-revision binding, complete-content re-run, trusted
    checker/policy versions, stop conditions.

## 5. Workflow: Trigger → Action → Expected Outcome → Verification

**Trigger.** A request to assess, review, promote, publish or gate a skill package,
or a hook/evaluator invocation that needs a deterministic verdict.

**Action.**

1. Resolve the exact candidate: worktree/commit, content manifest, and the effective
   skill roots for collision/overlap checks.
2. Run the single checker entry point with the pinned policy; capture machine-readable
   JSON and the content manifest.
3. For edits, first build the knowledge-preservation map (requirements, procedures,
   examples, constraints, evidence), then reorganize, then reconcile links and re-check.
4. For promotion, re-run the checker on the complete content being published, with the
   trusted checker/policy versions and the expected revision.
5. Record findings, dispositions and the bound verdict; do not edit approved skills.

**Expected Outcome.** A machine-readable verdict with one result per mandatory rule,
explicit `not_applicable` reasons, blocker/major/minor/advisory separation, a content
manifest, and a clear statement of what was not checked. Promotion proceeds only when
there are no blockers, every mandatory check ran, and the verdict matches the exact
revision and trusted tool versions.

**Verification.** Re-run the checker on the exact revision; confirm the manifest and
revision match the recorded verdict; confirm the self-test suite passes; for a
promotion, confirm the complete content (including deletions/renames) was checked and
that the trusted files were not replaced. Any failed, unavailable or mismatched check
stops the promotion.

## 6. Finding format

Every actionable finding contains:

- **Rule ID** and **severity** (BLOCKER, MAJOR, MINOR, ADVISORY).
- **Status** (pass, fail, warn, not_applicable, error).
- **Location** (file and section/line where applicable).
- **Evidence** (observed value, count, hash or command output).
- **Applicability** (why it applies, or an explicit not-applicable reason).
- **Rationale** and **authority** (portable spec, Hermes native behavior, local policy).
- **Proposed improvement** and **how to verify it**.
- **Revision binding** (commit, manifest hash, checker/policy versions).

Structural findings are distinct from semantic judgements: a deterministic check may
fail while a semantic question remains open, and vice versa. Never convert a WARN
into a PASS or a SKIP into a PASS.

## 7. Deterministic checker and exit codes

Single entry point (bundled with this skill under `scripts/`):

```
python3 scripts/check.py --skill <dir> [--root <dir> ...] \
  [--policy scripts/policy.yaml] [--format json] \
  [--manifest out.json] [--expect-revision <sha>] [--edit-manifest map.json] \
  [--self-test] [--strict-major]
```

Run it from the skill directory; the default policy resolves to `scripts/policy.yaml`
next to the checker, so the package works when copied without the repository.

Exit codes: `0` pass with no blockers and no incomplete checks; `1` BLOCKER(s);
`2` incomplete/error (missing policy, unreadable skill, internal failure, revision
mismatch, mandatory check not run); `3` no blockers but MAJOR/MINOR findings need
disposition.

The checker is deterministic and uses the Python standard library plus PyYAML (required; a missing
dependency is reported as a JSON error with exit code 2). It never executes skill code and does not
write bytecode into a package: Python syntax uses the built-in `compile()`, shell uses `bash -n`.
The `--self-test` suite proves the boundary fixtures (100/101 lines, 499/500/501 lines, duplicate keys,
name mismatch, broken references, path escapes); a failing required self-test fails the verdict (SQ-R08).
Token and line figures carry their counting convention and estimator; token figures are estimates.

## 8. Promotion, publication and trusted versions

Promotion uses a controlled publication step (`scripts/promote.py`): validate the candidate against the
exact reviewed Git tree (tracked changes, untracked additions, deletions and renames all refuse),
stage a copy under the skill name, revalidate it, compare manifests, and only then swap the
published package. The verdict is bound to (revision, manifest, checker/policy versions, schema).
A mandatory check that fails, is unavailable, or covers a different revision stops publication and
leaves the previous published revision in place. The controlled step is transactional: preflight the
verdict/archive destinations, stage only the verified manifest entries (no `__pycache__`, preserving
modes and symlinks), revalidate the staged copy, then activate content and verdict through one
boundary with rollback; refusal evidence is stored separately under `<published>/<name>.refusals/`
and previous versions in an archive outside the discovery root. A normal A-to-B update succeeds on
the first attempt; an inconsistent active package/verdict or an interrupted activation preserves the
previous content and its successful verdict. The companion hook is feedback-only for content:
repairs, multi-file edits, new skills and unrelated writes are allowed in `pre_tool_call`, while the
complete check binds at promotion. See
`references/promotion-and-publication.md` for the write-access matrix, the proposed read-only
published view, and the approval record.

The checker, policy, hook adapter and promotion step ship under `scripts/` inside this
skill. The gate treats the reviewed Git revision's skill bundle — including those files —
as the trusted artifact: a candidate cannot replace them without a reviewed PR, and every
verdict binds their SHA-256. Local hashes are evidence of integrity, not proof of access
control; protected branches and CI are the access control. The initial trusted
checker/policy is approved once and recorded; later policy changes follow the same reviewed
promotion path with a new policy version.
See `references/promotion-and-publication.md` for the write-access matrix, the proposed
read-only published view, and the approval record.

## 9. Hook integration and enforcement coverage

The narrow companion hook is a `pre_tool_call` adapter for reliably decidable
preconditions: it invokes the checker, blocks on BLOCKER, and fails closed on timeout,
missing checker or malformed output. Full-candidate validation is bound at promotion;
`pre_verify` findings are feedback, not the sole gate. It composes with the existing
worktree guard (guard first, checker second) and does not weaken it.

Coverage is reported per operation: `skill_manage`, supporting-file writes, deletes,
native batches, approval replay, installation/sync, promotion, `/learn`, explicit
`/refine`, automatic background review, Curator, and task completion. Any uncovered
write path is named with the control that keeps it outside the approved library or is
reported as a blocker. See `references/hook-integration.md`.

## 10. Limitations, non-goals and sources

- This skill does not validate ArchiMate semantics, operate Archi, or elicit
  requirements; those remain with `archimate` and `architecture-elicitation`.
- It does not execute skill code, models or external tools; it syntax-checks scripts.
- Token counts are estimates; line counts are physical lines with a stated convention.
- The 500-line, 5,000-token and 100-line TOC rules are guidance for the first pilot.
- Security checks are pattern-based within a declared scope, not a substitute for a
  dedicated secret scanner or human review.
- Authority order: Agent Skills specification (portable conformance), official vendors
  (model/harness behavior), official Hermes docs/source at the installed revision
  (native integration), explicitly approved user policy (local requirements),
  reproducible experiments (observed behavior), and session/repository conventions
  (context only).

References: `references/rule-catalogue.md`, `references/promotion-and-publication.md`,
`references/audit-method.md`, `references/hook-integration.md`.