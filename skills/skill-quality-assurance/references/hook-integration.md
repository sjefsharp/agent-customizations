# Hook integration and enforcement coverage

The companion hook is a narrow `pre_tool_call` adapter. It owns reliably decidable preconditions
and calls the single checker. It does not replace the existing worktree guard, and it does not
attempt to judge semantics.

## Contract

- **Event:** `pre_tool_call` (registered per profile; registration, allowlisting and config are
  separate checks verified in a fresh session).
- **Caller:** Hermes agent/tool runtime, for matched tools (`skill_manage`, file write/patch tools,
  and terminal/code execution where the adapter is configured).
- **Payload:** tool name, tool input (path, skill name, operation, batch/operations), session/cwd.
- **Timing:** before the tool executes; fail-closed on timeout, missing checker, malformed JSON,
  or internal error.
- **Blocking capability:** block with a message when the target/current skill has a BLOCKER finding
  or when a precondition cannot be verified. It does not block on MAJOR/MINOR (those are feedback
  and disposition items at promotion).
- **Failure behavior:** fail closed. If the checker cannot run, the operation is denied with a
  diagnostic. The adapter must not fall back to "allow" on error.
- **Independent publication control:** the hook is not the publication gate. Promotion re-runs the
  checker on complete content with trusted versions and stops on any failed/unavailable/mismatched check.

## Composition with the existing worktree guard

Order: existing worktree guard first (location, branch, no-stash, PR-from-worktree, fail-closed),
then the companion checker. The companion must not weaken the guard. If the companion is missing
or disabled, writes to `main`/the published view remain blocked by the guard, but worktree writes
are QA-unchecked until promotion — which is why promotion binds the complete-content check.

Full-candidate validation is bound at promotion (including deletions/renames). `pre_verify` is
scoped feedback, not the sole gate. Native staging and approval replay are verified separately:
a replay must re-run the checker on the exact content and must not inherit a stale verdict.

## Configuration, allowlisting, registration, observed behavior

These are distinct and must be recorded separately:

1. **Configuration** — the hook is present in profile config with event, matcher, timeout, fail-closed.
2. **Allowlisting** — the command/approval record exists and matches the script (mtime/hash).
3. **Registration** — a fresh session resolves the hook for the intended event and tool matcher.
4. **Observed behavior** — a real tool call is allowed/blocked as expected, including timeout,
   missing checker and malformed output.

A green synthetic run is not evidence of registration or of policy behavior. The current profile
has a known mtime-drift warning for the existing guard; this proposal does not modify live approvals
in this phase. Any live hook/config/allowlist change requires explicit approval and a fresh-session
verification.

## Coverage matrix (what the adapter can and cannot decide)

| Operation | pre_tool precondition | Promotion/complete check | Notes |
|---|---|---|---|
| `skill_manage` create/patch/delete | target skill (or parent) has no BLOCKER; create targets the approved worktree | full candidate incl. deletions/renames | New-skill creation may need `skills.create_dir`; if unset, the write target is outside the repo — stop and request the exact temporary configuration |
| Supporting-file writes | enclosing skill has no BLOCKER | full candidate | New files can introduce issues; promotion catches them |
| Deletes/renames | target skill no BLOCKER | complete content includes delete/rename | Stale verdicts must not be reused |
| Native batches/operations | all target skills no BLOCKER | complete content | Batch partial success must be re-checked |
| Approval replay | re-run on exact content | required | No stale verdict reuse |
| Installation/sync | target skill no BLOCKER | full candidate | Registry installs are outside the canonical repo; policy must exclude or route |
| Promotion | — | authoritative step | Trusted checker/policy; stop conditions |
| `/learn`, explicit `/refine` | affected skill no BLOCKER | full candidate | Background/automatic writers need routing or restriction |
| Automatic background review / Curator | where the tool surface is matched | full candidate | If a write path is unmatched, name the control or report a blocker |
| Task completion | — | — | Completion is not a substitute for promotion verification |

## Uncovered write paths

Any write path not matched by the hook (for example, a background process writing directly, a
registry installer, or a profile-local skill directory) must be controlled at the publication
boundary or reported as a blocker. Proposed reversible restrictions for the pilot (require explicit
approval before applying): pause the scheduled Curator and the scheduled worktree pruner; route or
pause background review writes; and set `skills.create_dir` to the authorized worktree so new skills
cannot land outside the repo. Restoration is the reverse, verified by discovery and drift checks.

## What this reference does not claim

It does not claim the hook is a sandbox or that it covers every possible write mechanism. It claims
a narrow, fail-closed precondition adapter plus a binding complete-content promotion check, with
uncovered paths named.