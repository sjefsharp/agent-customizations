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
REPO="$BASE/repo"; STAGE="$BASE/stage"
DROPINS="$HOME/.archi/dropins"
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(dirname "$SCRIPTS_DIR")"
BUILD="$SCRIPTS_DIR/build-jarchi.sh"

RUNS=2
TOTAL_PASS=0; TOTAL_FAIL=0; OVERALL=0

# --- provision the pinned jArchi source once (verify-all builds from $REPO,
#     so an empty $REPO must not silently produce a build failure) ---
PIN="9d9fe22f203561a7d24732fd90ea8fb71ee0328b"
if [ -d "$REPO/.git" ] && [ -d "$REPO/com.archimatetool.script/src" ]; then
  echo "[source] reusing existing jArchi checkout at $REPO"
else
  echo "[source] provisioning pinned jArchi source @ $PIN into $REPO"
  if [ -e "$REPO" ]; then
    # Never delete an existing directory: it may be a working checkout with
    # uncommitted changes or a user-owned path. Provision a fresh clone beside
    # it and leave the original untouched.
    ORIG_REPO="$REPO"
    FRESH_ROOT=$(mktemp -d "${BASE}/provision.XXXXXX")
    REPO="$FRESH_ROOT/repo"
    echo "[source] WARNING: $ORIG_REPO exists but is not a usable jArchi checkout;"
    echo "[source] preserving it and provisioning $REPO instead"
  fi
  git clone --quiet https://github.com/archimatetool/archi-scripting-plugin "$REPO" || {
    echo "[SOURCE FAIL] could not clone jArchi source"; OVERALL=1; }
fi
if [ "$OVERALL" -eq 0 ]; then
  git -C "$REPO" checkout --detach "$PIN" >/dev/null 2>&1 || {
    echo "[SOURCE FAIL] could not checkout pinned $PIN"; OVERALL=1; }
  HEAD=$(git -C "$REPO" rev-parse HEAD 2>/dev/null || echo missing)
  if [ "$HEAD" != "$PIN" ]; then
    echo "[SOURCE FAIL] HEAD=$HEAD != pinned $PIN"; OVERALL=1
  else
    echo "[source] pinned jArchi source verified @ $HEAD"
  fi
fi

# --- clean rebuild + install jArchi bundles ONCE (build is deterministic in
#     content; jar byte-hashes vary only by embedded timestamps) ---
if ! bash "$BUILD" "$REPO" "$STAGE" >/tmp/jarchi_build.log 2>&1; then
  echo "[BUILD FAIL] jArchi build failed (see /tmp/jarchi_build.log)"; OVERALL=1
else
  cp "$STAGE"/com.archimatetool.script.jar "$STAGE"/com.archimatetool.script.commandline.jar "$DROPINS/"
  echo "[build+install] jArchi bundles rebuilt from pinned source and installed into $DROPINS"
fi

for run in $(seq 1 "$RUNS"); do
  echo "======================================================================"
  echo " RUN $run/$RUNS — clean initial state (fresh fixtures/outputs; toolchain as built above)"
  echo "======================================================================"

  # --- native CLI suite (T01–T33) ---
  bash "$SCRIPTS_DIR/verify-archi-cli.sh" > "/tmp/native_$run.txt" 2>&1; N_EC=$?
  NP=$(grep -c '\[PASS\]' "/tmp/native_$run.txt"); NF=$(grep -c '\[FAIL\]' "/tmp/native_$run.txt")
  echo "  Native CLI suite : $NP passed, $NF failed (exit $N_EC)"

  # --- jArchi suite (T01–T11), fresh work dir ---
  bash "$SCRIPTS_DIR/verify-jarchi-cli.sh" > "/tmp/jarchi_$run.txt" 2>&1; J_EC=$?
  JP=$(grep -cE '^  \[PASS\]' "/tmp/jarchi_$run.txt"); JF=$(grep -cE '^  \[FAIL\]' "/tmp/jarchi_$run.txt")
  echo "  jArchi suite     : $JP passed, $JF failed (exit $J_EC)"

  # --- native view/content inspection production regression ---
  python3 "$SCRIPTS_DIR/verify_inspect_models.py" > "/tmp/inspect_$run.txt" 2>&1; IE=$?
  IP=$(grep -c '\[PASS\]' "/tmp/inspect_$run.txt"); IF=$(grep -c '\[FAIL\]' "/tmp/inspect_$run.txt")
  echo "  inspect_models   : $IP passed, $IF failed (exit $IE)"

  if [ "$N_EC" -eq 0 ] && [ "$J_EC" -eq 0 ] && [ "$IE" -eq 0 ] && [ "$NF" -eq 0 ] && [ "$JF" -eq 0 ] && [ "$IF" -eq 0 ]; then
    echo "  RUN $run: ALL PASS"
  else
    echo "  RUN $run: FAILURES PRESENT"; OVERALL=1
    grep -E '\[FAIL\]|SUMMARY|RESULTS' "/tmp/native_$run.txt" "/tmp/jarchi_$run.txt" "/tmp/inspect_$run.txt" 2>/dev/null | sed 's/^/    /'
  fi
  TOTAL_PASS=$((TOTAL_PASS + NP + JP + IP)); TOTAL_FAIL=$((TOTAL_FAIL + NF + JF + IF))
done

echo "======================================================================"
echo " FINAL: over $RUNS runs — ${TOTAL_PASS} passed, ${TOTAL_FAIL} failed"
if [ "$OVERALL" -eq 0 ] && [ "$TOTAL_FAIL" -eq 0 ]; then
  echo " ACCEPTANCE: PASS — native 33/33, jArchi 11/11 and inspect_models 14/14 in both clean runs (58/run × 2 = 116/116)"
  exit 0
else
  echo " ACCEPTANCE: FAIL"
  exit 1
fi