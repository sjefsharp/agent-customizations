#!/usr/bin/env bash
#
# verify-all.sh — complete verification: the official native Archi CLI suite
# (verify-archi-cli.sh, T01–T33) PLUS the jArchi functional suite
# (verify-jarchi-cli.sh, T01–T11) PLUS the native view/inspection production
# regression (verify_inspect_models.py, 14 checks), executed TWICE from
# equivalent clean initial states, with results aggregated.
#
# Clean initial state per run: rebuild jArchi from the pinned official source,
# reinstall the bundles into the per-user dropins, and generate fresh fixtures
# (both suites regenerate their own fixtures/outputs in fresh temp dirs).
#
# Architectural boundary: the ArchiMate model remains the Single Source of Truth.
# jArchi is a technical toolchain extension; semantic correctness is the archimate
# skill's responsibility and is not asserted here.
#
# Exit: 0 iff BOTH runs pass fully (native 33/33, jArchi 11/11 and
#       inspect_models 14/14 each time; 58/run × 2 clean runs = 116/116).
#
set -u

BASE="${BASE:-$(mktemp -d)}"
mkdir -p "$BASE" || { echo "[SETUP FAIL] cannot create BASE $BASE" >&2; exit 1; }
# Archi.ini resolves dropins to %user.home%/.archi/dropins. Run the build and
# every suite under an isolated HOME so the active ~/.archi/dropins is untouched.
REAL_HOME="${HOME:-/root}"
export HOME="$BASE/home"
mkdir -p "$HOME/.archi/dropins" "$HOME/Documents/Archi/scripts" || {
  echo "[SETUP FAIL] cannot create isolated Archi HOME/dropins/scripts under $HOME" >&2; exit 1; }

REPO="$BASE/repo"                 # optional pre-existing checkout; preserved, never used for build
STAGE="$BASE/stage"               # owned build staging
DROPINS="$HOME/.archi/dropins"    # isolated dropins for this run
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(dirname "$SCRIPTS_DIR")"
BUILD="$SCRIPTS_DIR/build-jarchi.sh"

# Test/override hooks keep the aggregate testable without changing production defaults.
NATIVE_SUITE="${NATIVE_SUITE:-$SCRIPTS_DIR/verify-archi-cli.sh}"
JARCHI_SUITE="${JARCHI_SUITE:-$SCRIPTS_DIR/verify-jarchi-cli.sh}"
INSPECT_SUITE="${INSPECT_SUITE:-$SCRIPTS_DIR/verify_inspect_models.py}"

RUNS="${RUNS:-2}"
EXPECT_NATIVE=33; EXPECT_JARCHI=11; EXPECT_INSPECT=14
EXPECT_PER_RUN=$((EXPECT_NATIVE + EXPECT_JARCHI + EXPECT_INSPECT))
EXPECT_TOTAL=$((EXPECT_PER_RUN * RUNS))
GOOD_RUNS=0
TOTAL_PASS=0; TOTAL_FAIL=0; OVERALL=0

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

# --- clean rebuild + install into the ISOLATED dropins; fail closed on errors. ---
if ! bash "$BUILD" "$BUILD_REPO" "$STAGE" >/tmp/jarchi_build.log 2>&1; then
  echo "[BUILD FAIL] jArchi build failed (see /tmp/jarchi_build.log)"; exit 1
fi
for j in com.archimatetool.script.jar com.archimatetool.script.commandline.jar; do
  if [ ! -s "$STAGE/$j" ]; then
    echo "[BUILD FAIL] missing/empty $STAGE/$j"; exit 1
  fi
done
if ! cp "$STAGE"/*.jar "$DROPINS/"; then
  echo "[INSTALL FAIL] could not install bundles into $DROPINS"; exit 1
fi
echo "[build+install] jArchi bundles rebuilt from pinned source and installed into ISOLATED $DROPINS (real HOME: $REAL_HOME)"

count_pass() { [ -f "$1" ] || { echo 0; return; }; awk '/\[PASS\]/{c++} END{print c+0}' "$1"; }
count_fail() { [ -f "$1" ] || { echo 0; return; }; awk '/\[FAIL\]/{c++} END{print c+0}' "$1"; }
run_suite() {
  local log=$1; shift
  timeout --kill-after=30s 900 "$@" >"$log" 2>&1
  return $?
}

for run in $(seq 1 "$RUNS"); do
  echo "======================================================================"
  echo " RUN $run/$RUNS — clean initial state (fresh fixtures/outputs; isolated HOME: $HOME)"
  echo "======================================================================"
  RUN_OK=1

  # --- native CLI suite (T01–T33) ---
  run_suite "/tmp/native_$run.txt" "$NATIVE_SUITE"; N_EC=$?
  NP=$(count_pass "/tmp/native_$run.txt"); NF=$(count_fail "/tmp/native_$run.txt")
  echo "  Native CLI suite : $NP passed, $NF failed (exit $N_EC)"
  if [ "$N_EC" -ne 0 ]; then echo "  NATIVE EXIT $N_EC (0 required; >=128 = timeout/signal)"; OVERALL=1; RUN_OK=0; fi
  if [ "$NP" -ne "$EXPECT_NATIVE" ]; then echo "  UNEXPECTED native PASS count: $NP (expected $EXPECT_NATIVE)"; OVERALL=1; RUN_OK=0; fi
  if [ "$NF" -ne 0 ]; then echo "  native FAIL count: $NF"; OVERALL=1; RUN_OK=0; fi

  # --- jArchi suite (T01–T11), fresh work dir ---
  run_suite "/tmp/jarchi_$run.txt" "$JARCHI_SUITE"; J_EC=$?
  JP=$(count_pass "/tmp/jarchi_$run.txt"); JF=$(count_fail "/tmp/jarchi_$run.txt")
  echo "  jArchi suite     : $JP passed, $JF failed (exit $J_EC)"
  if [ "$J_EC" -ne 0 ]; then echo "  JARCHI EXIT $J_EC (0 required; >=128 = timeout/signal)"; OVERALL=1; RUN_OK=0; fi
  if [ "$JP" -ne "$EXPECT_JARCHI" ]; then echo "  UNEXPECTED jArchi PASS count: $JP (expected $EXPECT_JARCHI)"; OVERALL=1; RUN_OK=0; fi
  if [ "$JF" -ne 0 ]; then echo "  jArchi FAIL count: $JF"; OVERALL=1; RUN_OK=0; fi

  # --- native view/content inspection production regression ---
  run_suite "/tmp/inspect_$run.txt" python3 "$INSPECT_SUITE"; IE=$?
  IP=$(count_pass "/tmp/inspect_$run.txt"); IF=$(count_fail "/tmp/inspect_$run.txt")
  echo "  inspect_models   : $IP passed, $IF failed (exit $IE)"
  if [ "$IE" -ne 0 ]; then echo "  INSPECT EXIT $IE (0 required; >=128 = timeout/signal)"; OVERALL=1; RUN_OK=0; fi
  if [ "$IP" -ne "$EXPECT_INSPECT" ]; then echo "  UNEXPECTED inspect PASS count: $IP (expected $EXPECT_INSPECT)"; OVERALL=1; RUN_OK=0; fi
  if [ "$IF" -ne 0 ]; then echo "  inspect FAIL count: $IF"; OVERALL=1; RUN_OK=0; fi

  if [ "$RUN_OK" -eq 1 ]; then
    echo "  RUN $run: ALL PASS ($NP+$JP+$IP = $EXPECT_PER_RUN expected)"
    GOOD_RUNS=$((GOOD_RUNS + 1))
  else
    echo "  RUN $run: FAILURES PRESENT"
    grep -E '\[FAIL\]|SUMMARY|RESULTS|UNEXPECTED|EXIT [1-9][0-9]*' "/tmp/native_$run.txt" "/tmp/jarchi_$run.txt" "/tmp/inspect_$run.txt" 2>/dev/null | sed 's/^/    /'
  fi
  TOTAL_PASS=$((TOTAL_PASS + NP + JP + IP)); TOTAL_FAIL=$((TOTAL_FAIL + NF + JF + IF))
done

echo "======================================================================"
echo " FINAL: over $RUNS runs — ${TOTAL_PASS} passed, ${TOTAL_FAIL} failed (expected ${EXPECT_TOTAL})"
if [ "$OVERALL" -eq 0 ] && [ "$TOTAL_FAIL" -eq 0 ] && [ "$TOTAL_PASS" -eq "$EXPECT_TOTAL" ] && [ "$GOOD_RUNS" -eq "$RUNS" ]; then
  echo " ACCEPTANCE: PASS — native $EXPECT_NATIVE/$EXPECT_NATIVE, jArchi $EXPECT_JARCHI/$EXPECT_JARCHI and inspect $EXPECT_INSPECT/$EXPECT_INSPECT per run; actual ${TOTAL_PASS}/${EXPECT_TOTAL} over ${GOOD_RUNS}/${RUNS} clean runs"
  exit 0
else
  echo " ACCEPTANCE: FAIL — expected ${EXPECT_TOTAL} passes over ${RUNS} clean runs; got ${TOTAL_PASS} passed/${TOTAL_FAIL} failed over ${GOOD_RUNS}/${RUNS} clean runs"
  exit 1
fi