# Verification safety gates and isolated regression matrix

Use this when changing a verification harness, build script, or acceptance gate. The default is fail closed: no PASS on missing isolation, installation failure, unexpected counts, timeouts/signals, or destructive state changes. Prove each gate with a synthetic failure; a happy-path run alone does not prove the gate.

## 1. Isolated HOME and dropins
- `verify-all.sh` treats `BASE` as a parent and creates a fresh private invocation root. Run suites under that root's HOME and verify the effective JVM `user.home` from a live child; configured environment values alone are not proof.
- Create `$HOME/Documents/Archi/scripts` under the isolated HOME when a test requires the CommonJS root. Before/after each run, compare active dropins contents and metadata; they must remain unchanged.
- Build the toolchain in a fresh clone under the invocation root. Preserve any supplied checkout (branch, HEAD, status, tracked diff, and untracked sentinels) on success and failure.

## 2. Build staging ownership
- Validate source and destination inputs before writes. Require a fresh staging child inside the invocation root; refuse every pre-existing staging path, including empty directories and paths with an ownership marker. A marker does not transfer ownership of caller data.
- Regression: unowned staging with/without sentinel, empty pre-existing staging, and symlinked staging -> nonzero exit; original paths, metadata, and sentinels remain unchanged. A fresh private stage -> builds both bundles.
- Never remove the supplied staging path itself. Clean only invocation-owned paths created during this execution, after containment and ownership checks.

## 3. Checkout preservation
- Create a synthetic checkout on a branch with an untracked sentinel. Run the isolated aggregate with that checkout supplied as the build source path. After the run, assert the branch, HEAD, `git status --porcelain`, and sentinel hash are unchanged. A detached reset would change the branch/HEAD or lose the sentinel; the test must fail if either changes.
- Never run `git checkout --detach` against a pre-existing checkout. Reset only the fresh build clone.

## 4. Aggregate count, exit, and timeout gate
- Stub one suite with 33 PASS lines and exit 0 while the others emit 11 and 14: the aggregate must fail with an unexpected native count, report 58/59, and 0/1 clean runs. An exit-0 suite with the wrong count is not a pass.
- The current exact identity contract is 34 native / 11 jArchi / 14 inspect per run: 59/run, 118 for two runs. Missing or extra identity/status, nonzero child exit, timeout, signal, SKIP, UNVERIFIED, or BLOCKED fails the aggregate.
- Give each suite a bounded timeout (900s with kill-after); treat timeout/signal exits as failures. Do not accept exit 0 alone.

## 5. T10 abort guard
- `./verify-archi-cli.sh --t10-guard-selftest` is a no-write selftest for the T10a invalid-load guard only. It rejects timeout/launch/signal statuses and requires exception output plus no saved file; it does not demonstrate `--abortOnException` or downstream-provider suppression.
- T10b is a separate differential: use a valid disposable model and real absolute-path script that proves execution, mutation, and the intended exception. Run the unflagged control and the `--abortOnException` invocation separately, with actual child statuses and separate output/artifact paths.
- Require the control to prove later-provider output and saved mutation; require the flagged run to suppress the later provider and inspect the saved model independently. Missing output alone is not rollback evidence.
- Current retained T10b evidence is FAIL: both control and flagged invocation exported CSV and saved the partial mutation after the exception. The pinned jArchi source explains the observed path: `RunScriptProvider.run()` calls `RunArchiScript.run()`, whose default `throwExceptions=false` catches `Throwable` and prints it (`RunArchiScript.java`, `run()` catch block), so the command-line provider returns normally and Archi's abort-on-provider-exception option has no exception to act on. Do not patch upstream Archi or jArchi or claim provider abort/rollback; the mandatory T10 gate remains open pending an authorized supported correction or explicit Architecture Authority disposition of the limitation.

## 6. Final isolated aggregate and commit gate
- Final aggregate evidence requires two independently isolated clean runs with 59/59 passing identities per run (118/118 total), 2/2 equivalent status sequences, valid machine-readable results, verified child statuses, unchanged active-dropins contents/metadata, and preserved caller checkout state.
- A scoped, validated correction may be committed and pushed to the existing authorized PR incrementally; this is not final acceptance. Do not mark the PR/Issue accepted or merge until all mandatory gates and external reviews/approvals pass. Keep unresolved material findings open.
- Use a parent filesystem with sufficient space. If provisioning or a suite fails, preserve evidence and caller-owned resources; correct a demonstrated root cause before rerunning, and do not repeat an unchanged failing command.
- A failed, partial, skipped, timed-out, unverified, or single-run result is never a full gate pass.