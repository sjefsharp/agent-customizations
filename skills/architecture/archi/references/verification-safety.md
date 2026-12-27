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

## 5. Native abort and scripting safety

- `./verify-archi-cli.sh --t10-guard-selftest` checks the invalid-load and artifact-absence guards without launching Archi.
- For native abort, compare two isolated invocations using the same valid disposable model and the same genuine native export-provider exception. The control must run the subsequent save provider and yield a valid reopenable model. The flagged invocation must show the same exception, terminate without a timeout, launch failure or signal, and leave the downstream save log and artifact absent. Runtime verification is currently blocked.
- The previous jArchi experiment recorded that the script provider caught the script exception and both invocations persisted partial changes. Use disposable working models, explicit success evidence and model validation before publishing. Keep the authoritative model outside the script's output paths.
- The aggregate now uses native Open Exchange XML export with a regular file as the would-be parent directory. It requires the expected export-provider stack trace and the same destination in both runs. The control save must parse and compare equal to the fixture. The flagged run requires absence of the save log, failure log from the save provider, file and dangling symlink. On the packaged Archi build, the CLI application returns Java `-1` on abort, which the launcher can surface as shell exit `255`. Only the flagged invocation can accept that code, with the same exception evidence and verified save suppression. The headless runner passes `--launcher.suppressErrors` so that the Equinox launcher reports the JVM exit instead of waiting in a graphical error window. The targeted native differential passed with this setting in an isolated profile with jArchi installed. Full-suite verification remains pending.

## 6. Final isolated aggregate and commit gate
- Final aggregate evidence requires two independently isolated clean runs with 59/59 passing identities per run (118/118 total), 2/2 equivalent status sequences, valid machine-readable results, verified child statuses, unchanged active-dropins contents/metadata, and preserved caller checkout state.
- A scoped, validated correction may be committed and pushed to the existing authorized PR incrementally; this is not final acceptance. Do not mark the PR/Issue accepted or merge until all mandatory gates and external reviews/approvals pass. Keep unresolved material findings open.
- Use a parent filesystem with sufficient space. If provisioning or a suite fails, preserve evidence and caller-owned resources; correct a demonstrated root cause before rerunning, and do not repeat an unchanged failing command.
- A failed, partial, skipped, timed-out, unverified, or single-run result is never a full gate pass.