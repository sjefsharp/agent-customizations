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
- **Timing:** before the tool executes. Content findings describe the current package.
- **Blocking capability:** a direct write to a resolved skill outside `SQA_AUTHORIZED_ROOTS`
  can be blocked if the current package has a BLOCKER. Authorized repairs, native authoring
  operations and unrelated writes can proceed under the existing worktree guard.
- **Failure behavior:** record missing or invalid checker output. An `allow` message is raw hook
  output and does not reach the agent as a directive. The publication gate requires a complete
  verdict from the trusted checker and policy.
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
| `skill_manage` create/patch/delete | the existing guard governs authoring location | full candidate incl. deletions/renames | Verify the resolved write target before enabling authoring |
| Direct supporting-file writes | a resolved skill outside authorized roots can trigger a block | full candidate | New files can introduce issues; promotion catches them |
| Deletes/renames and native batches | authoring can use intermediate states | complete content includes deletes/renames | Recheck the finished candidate |
| Approval replay | independent coverage to verify | required | Revalidate complete content before publication |
| Installation/sync | independent coverage to verify | full candidate | Registry installs are outside the canonical repo and need their own routing policy |
| Promotion | — | authoritative step | Trusted checker/policy; stop conditions |
| `/learn`, explicit `/refine` | depends on the resolved authoring path | full candidate | Background and automatic writers need routing or restriction |
| Automatic background review / Curator | where the tool surface is matched | full candidate | If a write path is unmatched, name the control or report a blocker |
| Task completion | — | — | Completion is not a substitute for promotion verification |

## Uncovered write paths

Any write path not matched by the hook (for example, a background process writing directly, a
registry installer, or a profile-local skill directory) must be controlled at the publication
boundary or reported as a blocker. Proposed reversible restrictions for the pilot (require explicit
approval before applying) include routing background review writes to a controlled worktree or
restricting the uncovered writer. Keep the worktree pruner enabled unless its interference is
demonstrated. Changing `skills.create_dir` adds a discovery root as well as an authoring target.
Verify discovery and drift after restoration.

## What this reference does not claim

It does not claim the hook is a sandbox or that it covers every possible write mechanism. It claims
a narrow, fail-closed precondition adapter plus a binding complete-content promotion check, with
uncovered paths named.
