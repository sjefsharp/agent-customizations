# Verification safety gates and isolated regression matrix

Use this when changing a verification harness, build script, or acceptance gate. The default is fail closed: no PASS on missing isolation, installation failure, unexpected counts, timeouts/signals, or destructive state changes. Prove each gate with a synthetic failure; a happy-path run alone does not prove the gate.

## 1. Isolated HOME and dropins
- Archi.ini resolves dropins to `%user.home%/.archi/dropins`. Run the build and all suites under a per-run HOME (for example `$BASE/home`) and install there. Never install into the active `~/.archi/dropins`.
- Create `$HOME/Documents/Archi/scripts` under the isolated HOME as well. Without that CommonJS root, a T10 abort invocation can time out (`124`), which the T10 guard correctly rejects; the aggregate would fail on a harness-setup gap, not a model behavior.
- Before/after the run, compare SHA-256 of the active dropins jars (and, if practical, other active-home state). They must be unchanged. A verification run that changes them is not isolated.
- Build the toolchain in a fresh clone under the run's temp root and reset only that clone. Preserve any supplied checkout (`$BASE/repo`): branch, HEAD, status, and untracked sentinels must be unchanged.

## 2. Build staging ownership
- `build-jarchi.sh` must refuse a non-empty staging directory that lacks `.build-jarchi.owner`. It may remove only its own `build/` directory and its two jar outputs; it must not `rm -rf` the supplied staging directory itself.
- Regression: non-empty unowned staging containing a sentinel file -> nonzero exit, sentinel intact. Empty or marker-owned staging -> builds and produces the two expected jars. A successful build must still produce both bundles.

## 3. Checkout preservation
- Create a synthetic checkout on a branch with an untracked sentinel. Run the isolated aggregate with that checkout supplied as the build source path. After the run, assert the branch, HEAD, `git status --porcelain`, and sentinel hash are unchanged. A detached reset would change the branch/HEAD or lose the sentinel; the test must fail if either changes.
- Never run `git checkout --detach` against a pre-existing checkout. Reset only the fresh build clone.

## 4. Aggregate count, exit, and timeout gate
- Stub one suite with 32 PASS lines and exit 0 while the others emit 11 and 14: the aggregate must fail with an unexpected native count, report 57/58, and 0/1 clean runs. An exit-0 suite with the wrong count is not a pass.
- A real run must be 33 native / 11 jArchi / 14 inspect per run, 58/run, and 116/2 runs. Any missing/extra PASS, nonzero exit, or timeout/signal (124, 125-127, >=128) fails the aggregate.
- Give each suite a bounded timeout (for example 900s with kill-after); treat timeout/signal exits as failures. Do not accept exit 0 alone.

## 5. T10 abort guard
- Run `./verify-archi-cli.sh --t10-guard-selftest`; it must PASS. It accepts a completed exit 0 or genuine 1/2 only with exception output and no save; rejects 124 (timeout), 125-127, >=128, and an existing save file. `-a/--abortOnException` hangs on exceptions in this build (>300s), so T10 omits it; a timeout or signal must never be a successful abort.
- A timeout or signal must never be a successful abort. A hung process must fail.

## 6. Final isolated aggregate and commit gate
- Run one isolated 2-run aggregate with a preexisting checkout and isolated HOME. Require exit 0, 116/116, 2/2 clean runs, unchanged active dropins hashes, and unchanged checkout state. Only then commit/push.
- Use a BASE on a filesystem with sufficient space; `/tmp` tmpfs can be exhausted by isolated dropins/build clones and cause clone failures. If a final run stops before the suites with `Disk quota exceeded`, move/clean only our own test artifacts and rerun on a roomy filesystem; do not treat the failed run as a result.
- Do not commit on partial or single-run evidence. If a foreground time cap kills a wrapper, inspect the log and rerun in background with notification; do not treat the killed run as a result.