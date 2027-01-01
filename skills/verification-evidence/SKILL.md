---
name: verification-evidence
description: "Use when planning or reporting verification evidence."
license: MIT
compatibility: Requires a terminal with the verification tool under review and its documented full/partial modes.
metadata:
  version: "1.0.0"
---

# Verification Evidence

`verification-evidence` turns a verification claim into evidence a reviewer can trust. It covers how to choose the level of verification, how to read a tool's full versus partial modes, how to classify pass/fail/skip/partial, and how to report acceptance criteria and limitations so a green exit is not mistaken for full coverage. It is tool-agnostic: the specific commands come from the tool under review, not from this skill.

Every report separates the claim, the verification level, the mode, the coverage, the verdict, and what was not proven. A structural PASS is not semantic correctness, a synthetic pass is not production acceptance, and a SKIP is not a PASS.

## Table of Contents

- [1. When to Use](#1-when-to-use)
- [2. Do Not Activate](#2-do-not-activate)
- [3. Core Rules](#3-core-rules)
- [4. Verification Levels](#4-verification-levels)
- [5. Procedure](#5-procedure)
- [6. Reporting Template](#6-reporting-template)
- [7. Pitfalls](#7-pitfalls)
- [8. Non-goals and Sources](#8-non-goals-and-sources)

## 1. When to Use

Use this skill when:

- You need to plan, run, or review verification of an architecture, model, software system, integration, or operational change.
- A tool reports a pass, exit 0, or SKIP and you need to decide whether that is full acceptance.
- You must compare a partial run with a full run, or explain why a check was not executed.
- You are writing verification evidence for a review, audit, handover, or release decision.

Do not use it to replace a tool's own semantic validator, to approve a skill package, or to substitute for human acceptance. Those belong to their own owners.

## 2. Do Not Activate

Do not activate this skill when:

- The task is to operate one specific tool and its documented commands are sufficient; use the tool's own instructions and report its mode and coverage.
- The task is to certify semantic correctness or obtain a human decision; this skill structures the evidence, it does not supply the judgment.
- The task is a one-off question answered by reading one report; use a lighter read-only path and record why no full assessment was needed.

## 3. Core Rules

1. **Define the claim and the acceptance criteria before running.** State what must be true, at which verification level, and what evidence would satisfy it. A criterion added after a failure is a new claim, not the original one.
2. **Choose the level and the mode.** Separate structural/technical, semantic, production/coherence, operational, and human acceptance. A full run and a partial run are different gates; never compare them as if they were the same.
3. **Report mode and coverage separately from the verdict.** Give the mode (full or partial), the manifest/expectation status, the checks run, the checks skipped, and the exit code. An exit 0 is an exit code, not coverage.
4. **SKIP is not PASS.** A skipped check must be named, with the reason. In CI, use the tool's fail-closed manifest or require-manifest setting so a missing artifact or coverage gap fails instead of passing partial.
5. **A passing suite is not integration, semantic, or human acceptance.** Report verification domains separately and state what was not proven. Do not let one level's PASS gate another level.
6. **Pin machine-readable artifacts to tagged releases.** `master` can change bytes without changing semantics; record the commit SHA or artifact version for auditability. A reproducible result needs a pinned input and a clean-room run.
7. **Re-run and compare.** One run is an observation, not a reproducibility claim. Re-run from a clean copy and compare the summary; if outputs differ, report the difference before claiming a result.
8. **Do not edit a production model or system to make a checker pass.** Report the finding separately and keep the change scoped; a green result obtained by weakening the criterion is not acceptance.

## 4. Verification Levels

| Need | Typical level | Evidence to request | Report as |
|---|---|---|---|
| Existence/structure | Load, import, schema, identity | Count and type distribution; schema/round-trip result; duplicate/identity checks | pass/fail; note representation limits |
| Behavior | Rule suite, test cases, counterexample | Cases passed/failed; expected/prohibited combinations; reproducer | pass/fail/skip; name skipped cases |
| Production/coherence | Full gate with manifest | 22/22-style full coverage, reproducibility, manifest path | full pass/fail; partial only when clearly labeled |
| Semantic | Rule catalogue/engine, normative source | Cases exercised, matrix/source version, known gaps | pass/fail as encoded; not independent normative verification |
| Operational | CLI, import/export, round-trip, drop-ins | Capability inventory, counts, genuine gaps | pass/fail/limited; record unverified paths |
| Human | Review, acceptance, audit | Named reviewer, decision, criteria | accepted/rejected; record rationale |

The level names are a vocabulary, not a mandate: use the tool's own terms when they are more precise. The important boundary is that each row states what the evidence does and does not prove.

## 5. Procedure

1. Write the acceptance question and criteria: the claim, the level, the mode, the evidence, and the decision that depends on it. If full coverage is required and no manifest or expectation exists, stop and request one instead of accepting a partial result.
2. Select the tool's full/partial mode and its fail-closed option. Record the command, the manifest/expectation path, and the input version/SHA.
3. Run the gate and capture the JSON or summary. Extract the rule/level results, counts, SKIPs, and exit code; do not rely on a single terminal line.
4. Map each failure to its level and rule. Fix the smallest scoped change; re-run the same gate. If a failure is a tool limitation, report it as a limitation, not a code defect.
5. Re-run from a clean copy of the exact input and compare the summary. Check that no new or modified files were introduced by the run.
6. Report using the template in section 6. Separate pass/fail/skip/partial, state the limitations, and name the next gate. Do not convert SKIP into PASS or exit 0 into full coverage.
7. For a review or release decision, attach the evidence, the criteria, and the limitations; the decision maker can see what was proven and what remains open.

## 6. Reporting Template

```text
Claim:
Level(s):
Mode: full | partial | with manifest | without manifest
Coverage: checks run / checks total; SKIP count
Verdict: pass | fail | partial | inconclusive
Evidence/command:
Input version/SHA:
Limitations:
Not proven:
Next gate:
```

A partial verdict must name the missing coverage and what a full run would add. A pass must name the level and mode; a pass at one level does not close another.

## 7. Pitfalls

- **A no-manifest run can exit 0.** Read the coverage status before reporting clean; a partial run with SKIPs is not a full pass.
- **A SKIP is not a PASS.** A suite with many SKIPs is not a suite that exercised the full matrix; name the skips and the reason.
- **A passing suite is not integration acceptance.** Structural, semantic, production, operational, and human acceptance are separate domains.
- **Do not compare partial and full runs as the same gate.** A partial result is a scope statement, not a weaker pass.
- **Do not treat one run as reproducible.** Re-run from a clean copy and compare; pin the input and the tool version.
- **Do not use unpinned `master` artifacts for auditability.** Pin tagged releases or commit SHAs and record which artifact was used.
- **Do not lower acceptance criteria to make a suite green.** If a criterion is wrong, change it as a separate, approved change with a new claim.

## 8. Non-goals and Sources

Non-goals: semantic correctness, tool certification, human acceptance, promotion/publication, and domain-specific rule logic. This skill structures evidence and reporting; it does not validate the tool's internals or replace its own validator.

Sources: the tool under review's documented modes and exit-code contract; the project's verification manifest or expectation file; review/audit evidence standards. Use the tool's terms for levels and verdicts when they are more precise than this vocabulary.
