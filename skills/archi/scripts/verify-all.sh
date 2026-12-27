#!/usr/bin/env bash
#
# verify-all.sh — complete verification: the official native Archi CLI suite
# (verify-archi-cli.sh, T01–T33) PLUS the jArchi functional suite
# (verify-jarchi-cli.sh, T01–T11) PLUS the native view/inspection production
# regression (verify_inspect_models.py, 14 checks).
#
# Contracts (reported explicitly; never collapsed into a bare PASS):
#   FULL COVERAGE      all mandatory checks pass. One clean run is sufficient
#                      to establish full coverage (AC-06).
#   REPRODUCIBILITY    two clean equivalent runs with identical status
#                      sequences. Requires RUNS>=2; a single run is
#                      "NOT ESTABLISHED", not a pass.
#
# Execution isolation: every artifact is under a private per-invocation root
# (BASE, default mktemp -d 0700). Archi/jArchi run with
# JAVA_TOOL_OPTIONS=-Duser.home=<BASE>/home so the real ~/.archi/dropins is
# not used or written. Logs/results are never shared /tmp names.
#
# Exit: 0 iff FULL COVERAGE and (RUNS==1 or REPRODUCIBILITY); 1 otherwise.
# This script reports TECHNICAL results only; it does not grant architectural
# acceptance, independent review, human approval or merge eligibility.
#
set -u

usage() {
  cat <<'EOF'
Usage: verify-all.sh [--help]
  RUNS=<n>   number of clean runs (default 2; must be a positive integer >= 1)
  BASE=<dir> private invocation root (default: fresh mktemp -d; recommended default)
Env: NATIVE_SUITE, JARCHI_SUITE, INSPECT_SUITE (test hooks; production defaults unchanged)
EOF
}
case "${1:-}" in -h|--help) usage; exit 0;; esac

BASE="${BASE:-$(mktemp -d "${TMPDIR:-/tmp}/skills-verify.XXXXXX")}"
mkdir -p "$BASE" || { echo "[SETUP FAIL] cannot create BASE $BASE" >&2; exit 1; }
chmod 700 "$BASE" 2>/dev/null || true

# --- private per-invocation root; no shared /tmp log names below -------------
REAL_HOME="${HOME:-/root}"
export HOME="$BASE/home"
export TMPDIR="$BASE/tmp"
export XDG_CONFIG_HOME="$BASE/config"
mkdir -p "$HOME/.archi/dropins" "$HOME/Documents/Archi/scripts" \
         "$TMPDIR" "$XDG_CONFIG_HOME" "$BASE/logs" "$BASE/lock" || {
  echo "[SETUP FAIL] cannot create isolated root under $BASE" >&2; exit 1; }
# Java resolves user.home from the passwd entry, NOT from $HOME. Passing only
# HOME would leave Archi using the real ~/.archi (observed defect).
export JAVA_TOOL_OPTIONS="-Duser.home=$HOME ${JAVA_TOOL_OPTIONS:-}"
DROPINS="$HOME/.archi/dropins"
REPO="$BASE/repo"                 # preserved, never used for build
STAGE="$BASE/stage"               # owned build staging
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(dirname "$SCRIPTS_DIR")"
BUILD="$SCRIPTS_DIR/build-jarchi.sh"

# Test/override hooks keep the aggregate testable without changing defaults.
NATIVE_SUITE="${NATIVE_SUITE:-$SCRIPTS_DIR/verify-archi-cli.sh}"
JARCHI_SUITE="${JARCHI_SUITE:-$SCRIPTS_DIR/verify-jarchi-cli.sh}"
INSPECT_SUITE="${INSPECT_SUITE:-$SCRIPTS_DIR/verify_inspect_models.py}"

# --- validate RUNS fail-closed before any work (no 0/0 PASS) ------------------
RUNS="${RUNS:-2}"
case "$RUNS" in
  ''|*[!0-9]*) echo "ERROR: RUNS must be a positive integer (got '$RUNS')" >&2; exit 2;;
esac
if [ "$RUNS" -lt 1 ]; then
  echo "ERROR: RUNS must be >= 1 (got '$RUNS')" >&2; exit 2
fi

EXPECT_NATIVE=33; EXPECT_JARCHI=11; EXPECT_INSPECT=14
EXPECT_PER_RUN=$((EXPECT_NATIVE + EXPECT_JARCHI + EXPECT_INSPECT))
EXPECT_TOTAL=$((EXPECT_PER_RUN * RUNS))
GOOD_RUNS=0
TOTAL_PASS=0; TOTAL_FAIL=0; OVERALL=0
ISOLATION_OK=1

real_dropins_hash() {
  local d="$REAL_HOME/.archi/dropins"
  if [ -d "$d" ]; then
    find "$d" -maxdepth 1 -type f -name '*.jar' -print0 2>/dev/null \
      | sort -z | xargs -0 sha256sum 2>/dev/null | sha256sum | cut -d' ' -f1
  else
    echo "none"
  fi
}
REAL_BEFORE="$(real_dropins_hash)"

# --- provision a FRESH pinned clone for the build. Never mutate REPO or any
#     existing checkout; the only checkout reset is this temp build clone. ---
PIN="9d9fe22f203561a7d24732fd90ea8fb71ee0328b"
if [ -e "$REPO" ]; then
  echo "[source] preserving existing checkout $REPO (not used for build)"
fi
BUILD_ROOT="$(mktemp -d "$BASE/build.XXXXXX")" || { echo "[SOURCE FAIL] cannot create build root"; exit 1; }
BUILD_REPO="$BUILD_ROOT/repo"
git clone --quiet https://github.com/archimatetool/archi-scripting-plugin "$BUILD_REPO" || {
  echo "[SOURCE FAIL] could not clone pinned jArchi source"; exit 1; }
git -C "$BUILD_REPO" checkout --detach "$PIN" >/dev/null 2>&1 || {
  echo "[SOURCE FAIL] could not checkout pinned $PIN"; exit 1; }
HEAD=$(git -C "$BUILD_REPO" rev-parse HEAD 2>/dev/null || echo missing)
if [ "$HEAD" != "$PIN" ]; then
  echo "[SOURCE FAIL] HEAD=$HEAD != pinned $PIN"; exit 1
fi
echo "[source] fresh pinned build clone verified @ $HEAD"

# --- clean rebuild + install into the ISOLATED dropins; fail closed. ---------
if ! bash "$BUILD" "$BUILD_REPO" "$STAGE" >"$BASE/logs/jarchi_build.log" 2>&1; then
  echo "[BUILD FAIL] jArchi build failed (see $BASE/logs/jarchi_build.log)"; exit 1
fi
for j in com.archimatetool.script.jar com.archimatetool.script.commandline.jar; do
  if [ ! -s "$STAGE/$j" ]; then
    echo "[BUILD FAIL] missing/empty $STAGE/$j"; exit 1
  fi
done
if ! cp "$STAGE"/*.jar "$DROPINS/"; then
  echo "[INSTALL FAIL] could not install bundles into $DROPINS"; exit 1
fi
echo "[build+install] jArchi rebuilt from pinned source and installed into ISOLATED $DROPINS"
echo "[isolation] real HOME: $REAL_HOME | isolated user.home: $HOME (JAVA_TOOL_OPTIONS)"
echo "[isolation] real dropins jar hash before: $REAL_BEFORE"

count_pass() { [ -f "$1" ] || { echo 0; return; }; grep -c '\[PASS\]' "$1" 2>/dev/null || true; }
count_fail() { [ -f "$1" ] || { echo 0; return; }; grep -c '\[FAIL\]' "$1" 2>/dev/null || true; }
status_sig() { cat "$1" 2>/dev/null | grep -oE '\[(PASS|FAIL|SKIP|UNVERIFIED|BLOCKED|INFO)\]' | tr '\n' ' '; }
run_suite() {
  local log=$1; shift
  timeout --kill-after=30s 900 "$@" >"$log" 2>&1
  return $?
}

for run in $(seq 1 "$RUNS"); do
  echo "======================================================================"
  echo " RUN $run/$RUNS — clean initial state (fresh fixtures/outputs; isolated user.home: $HOME)"
  echo "======================================================================"
  RUN_OK=1

  # --- native CLI suite (T01–T33) ---
  run_suite "$BASE/logs/native_$run.txt" "$NATIVE_SUITE"; N_EC=$?
  NP=$(count_pass "$BASE/logs/native_$run.txt"); NF=$(count_fail "$BASE/logs/native_$run.txt")
  echo "  Native CLI suite : $NP passed, $NF failed (exit $N_EC)"
  if [ "$N_EC" -ne 0 ]; then
    if [ "$N_EC" -ge 128 ]; then echo "  NATIVE EXIT $N_EC (timeout/signal)"; else echo "  NATIVE EXIT $N_EC (non-zero)"; fi
    OVERALL=1; RUN_OK=0
  fi
  if [ "$NP" -ne "$EXPECT_NATIVE" ]; then echo "  UNEXPECTED native PASS count: $NP (expected $EXPECT_NATIVE)"; OVERALL=1; RUN_OK=0; fi
  if [ "$NF" -ne 0 ]; then echo "  native FAIL count: $NF"; OVERALL=1; RUN_OK=0; fi

  # --- jArchi suite (T01–T11), private work dir + per-invocation lock ---
  ARCHI_LOCK="$BASE/lock/jarchi.lock" SCRATCH_ROOT="$TMPDIR" \
    run_suite "$BASE/logs/jarchi_$run.txt" "$JARCHI_SUITE"; J_EC=$?
  JP=$(count_pass "$BASE/logs/jarchi_$run.txt"); JF=$(count_fail "$BASE/logs/jarchi_$run.txt")
  echo "  jArchi suite     : $JP passed, $JF failed (exit $J_EC)"
  if [ "$J_EC" -ne 0 ]; then
    if [ "$J_EC" -ge 128 ]; then echo "  JARCHI EXIT $J_EC (timeout/signal)"; else echo "  JARCHI EXIT $J_EC (non-zero)"; fi
    OVERALL=1; RUN_OK=0
  fi
  if [ "$JP" -ne "$EXPECT_JARCHI" ]; then echo "  UNEXPECTED jArchi PASS count: $JP (expected $EXPECT_JARCHI)"; OVERALL=1; RUN_OK=0; fi
  if [ "$JF" -ne 0 ]; then echo "  jArchi FAIL count: $JF"; OVERALL=1; RUN_OK=0; fi

  # --- native view/content inspection production regression ---
  run_suite "$BASE/logs/inspect_$run.txt" python3 "$INSPECT_SUITE"; IE=$?
  IP=$(count_pass "$BASE/logs/inspect_$run.txt"); IF=$(count_fail "$BASE/logs/inspect_$run.txt")
  echo "  inspect_models   : $IP passed, $IF failed (exit $IE)"
  if [ "$IE" -ne 0 ]; then
    if [ "$IE" -ge 128 ]; then echo "  INSPECT EXIT $IE (timeout/signal)"; else echo "  INSPECT EXIT $IE (non-zero)"; fi
    OVERALL=1; RUN_OK=0
  fi
  if [ "$IP" -ne "$EXPECT_INSPECT" ]; then echo "  UNEXPECTED inspect PASS count: $IP (expected $EXPECT_INSPECT)"; OVERALL=1; RUN_OK=0; fi
  if [ "$IF" -ne 0 ]; then echo "  inspect FAIL count: $IF"; OVERALL=1; RUN_OK=0; fi

  status_sig "$BASE/logs/native_$run.txt" "$BASE/logs/jarchi_$run.txt" "$BASE/logs/inspect_$run.txt" \
    > "$BASE/logs/sig_$run.txt"

  if [ "$RUN_OK" -eq 1 ]; then
    echo "  RUN $run: ALL PASS ($NP+$JP+$IP = $EXPECT_PER_RUN expected)"
    GOOD_RUNS=$((GOOD_RUNS + 1))
  else
    echo "  RUN $run: FAILURES PRESENT"
    grep -E '\[FAIL\]|SUMMARY|RESULTS|UNEXPECTED|EXIT [1-9][0-9]*' \
      "$BASE/logs/native_$run.txt" "$BASE/logs/jarchi_$run.txt" "$BASE/logs/inspect_$run.txt" 2>/dev/null | sed 's/^/    /'
  fi
  TOTAL_PASS=$((TOTAL_PASS + NP + JP + IP)); TOTAL_FAIL=$((TOTAL_FAIL + NF + JF + IF))
done

# --- isolation evidence: real dropins must be untouched ----------------------
REAL_AFTER="$(real_dropins_hash)"
if [ "$REAL_BEFORE" != "$REAL_AFTER" ]; then
  echo "[isolation] BLOCKED — real ~/.archi/dropins jar hash changed during verification"
  echo "           before=$REAL_BEFORE after=$REAL_AFTER"
  ISOLATION_OK=0
else
  echo "[isolation] OK — real ~/.archi/dropins jar hash unchanged: $REAL_BEFORE"
fi

# --- contract computation ----------------------------------------------------
FULL=0
if [ "$OVERALL" -eq 0 ] && [ "$TOTAL_FAIL" -eq 0 ] && [ "$TOTAL_PASS" -eq "$EXPECT_TOTAL" ] && [ "$GOOD_RUNS" -eq "$RUNS" ]; then
  FULL=1
fi

REP=0
if [ "$FULL" -eq 1 ] && [ "$RUNS" -ge 2 ]; then
  SAME=1
  for r in $(seq 2 "$RUNS"); do
    if ! cmp -s "$BASE/logs/sig_1.txt" "$BASE/logs/sig_$r.txt"; then SAME=0; fi
  done
  if [ "$SAME" -eq 1 ]; then REP=1; fi
fi

echo "======================================================================"
echo " FINAL: over $RUNS runs — ${TOTAL_PASS} passed, ${TOTAL_FAIL} failed (expected ${EXPECT_TOTAL})"
echo " CONTRACT: FULL COVERAGE: $([ "$FULL" -eq 1 ] && echo YES || echo NO)"
if [ "$REP" -eq 1 ]; then
  echo " REPRODUCIBILITY: YES (identical status sequences over $RUNS clean runs)"
elif [ "$RUNS" -ge 2 ]; then
  echo " REPRODUCIBILITY: NO (status sequences differ across clean runs)"
else
  echo " REPRODUCIBILITY: NOT ESTABLISHED (single run; two clean equivalent runs required)"
fi
echo " ISOLATION: $([ "$ISOLATION_OK" -eq 1 ] && echo OK || echo BLOCKED)"
if [ "$FULL" -eq 1 ] && { [ "$RUNS" -eq 1 ] || [ "$REP" -eq 1 ]; } && [ "$ISOLATION_OK" -eq 1 ]; then
  echo " TECHNICAL RESULT: PASS (full coverage${RUNS:+ with reproducibility})"
  echo " ACCEPTANCE: NOT GRANTED BY AUTOMATION — independent review, human approval and merge eligibility are separate"
  exit 0
else
  echo " TECHNICAL RESULT: FAIL/PARTIAL — full coverage or reproducibility or isolation not established"
  echo " ACCEPTANCE: NOT GRANTED BY AUTOMATION — independent review, human approval and merge eligibility are separate"
  exit 1
fi