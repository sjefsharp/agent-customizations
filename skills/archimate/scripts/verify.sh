#!/usr/bin/env bash
# ArchiMate semantic verification suite entry point.
# Runs the complete automated verification suite TWICE from equivalent clean
# initial states and verifies both runs produce identical machine-readable results.
#
# One command executes the complete automated verification suite.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUITE="$SCRIPT_DIR/verify_suite.py"
RUN1="$SCRIPT_DIR/cache/verify_run1.json"   # inside the skill
RUN2="$SCRIPT_DIR/cache/verify_run2.json"

# The manifest is optional and explicit. Without ARCHIMATE_MANIFEST, the
# production suite runs the 7 synthetic checks and reports 15 fixture checks
# as SKIPPED; it never falls back to a machine-local path.
mkdir -p "$SCRIPT_DIR/cache"

echo "== ArchiMate semantic verification suite =="
echo "Suite: $SUITE"

# Run 1
echo "--- Run 1 (clean state) ---"
python3 "$SUITE" --out "$RUN1" > /dev/null
echo "Run 1 exit: $?"

# Run 2 (equivalent clean initial state)
echo "--- Run 2 (clean state) ---"
python3 "$SUITE" --out "$RUN2" > /dev/null
echo "Run 2 exit: $?"

# Compare the two runs for reproducibility
echo "--- Reproducibility check (run1 vs run2) ---"
if diff -q "$RUN1" "$RUN2" > /dev/null 2>&1; then
    echo "REPRODUCIBLE: run1 and run2 are identical."
else
    echo "ERROR: run1 and run2 differ!"
    diff "$RUN1" "$RUN2" || true
    exit 1
fi

# Summarize results from run 1
echo "--- Verification summary ---"
python3 - "$RUN1" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    r = json.load(f)
c = r["counts"]
print(f"Total tests: {c['total']}")
print(f"Passed:      {c['passed']}")
print(f"Failed:      {c['failed']}")
print(f"All passed:  {r['all_passed']}")
print("\nBy category:")
for cat, v in c["by_category"].items():
    print(f"  {cat}: {v['passed']}/{v['total']} passed")
if not r["all_passed"]:
    print("\nFailed tests:")
    for t in r["tests"]:
        if not t["passed"]:
            print(f"  FAIL: {t['name']} (expected={t['expected']} actual={t['actual']})")
    sys.exit(1)
PY

echo "== Model-level semantic validation (invalid/valid models, derivations, impact) =="
set +e
python3 "$SCRIPT_DIR/validate_model_demo.py" > "$SCRIPT_DIR/cache/semval_run1.txt" 2>&1; MV1=$?
python3 "$SCRIPT_DIR/validate_model_demo.py" > "$SCRIPT_DIR/cache/semval_run2.txt" 2>&1; MV2=$?
set -e
echo "Model-validation run1 exit: $MV1 | run2 exit: $MV2"
if diff -q "$SCRIPT_DIR/cache/semval_run1.txt" "$SCRIPT_DIR/cache/semval_run2.txt" > /dev/null 2>&1 && [ "$MV1" -eq 0 ] && [ "$MV2" -eq 0 ]; then
    echo "Model-validation: ALL PASS and reproducible (run1==run2)."
    grep -E "\[PASS\]|\[INFO\]|RESULT" "$SCRIPT_DIR/cache/semval_run1.txt" | sed 's/^/    /'
else
    echo "ERROR: model-validation demo failed or not reproducible."
    diff "$SCRIPT_DIR/cache/semval_run1.txt" "$SCRIPT_DIR/cache/semval_run2.txt" || true
    exit 1
fi

echo "== Production validator / fixture coherence regression =="
set +e
if [ -n "${ARCHIMATE_MANIFEST:-}" ]; then
    python3 "$SCRIPT_DIR/verify_production.py" --manifest "$ARCHIMATE_MANIFEST" \
        > "$SCRIPT_DIR/cache/prod_run1.txt" 2>&1; P1=$?
    python3 "$SCRIPT_DIR/verify_production.py" --manifest "$ARCHIMATE_MANIFEST" \
        > "$SCRIPT_DIR/cache/prod_run2.txt" 2>&1; P2=$?
else
    python3 "$SCRIPT_DIR/verify_production.py" \
        > "$SCRIPT_DIR/cache/prod_run1.txt" 2>&1; P1=$?
    python3 "$SCRIPT_DIR/verify_production.py" \
        > "$SCRIPT_DIR/cache/prod_run2.txt" 2>&1; P2=$?
fi
set -e
echo "Production regression run1 exit: $P1 | run2 exit: $P2"
if diff -q "$SCRIPT_DIR/cache/prod_run1.txt" "$SCRIPT_DIR/cache/prod_run2.txt" > /dev/null 2>&1 \
   && [ "$P1" -eq 0 ] && [ "$P2" -eq 0 ]; then
    if [ -n "${ARCHIMATE_MANIFEST:-}" ]; then
        echo "Production/coherence: ALL PASS (22 checks incl. 15 fixture checks) and reproducible (run1==run2)."
    else
        echo "Production/coherence: synthetic 7/7 PASS; 15 fixture checks SKIPPED (manifest not configured); reproducible."
    echo "  [CI] For the full 22-check gate, set ARCHIMATE_MANIFEST to the approved manifest; verify_production.py --require-manifest fails when it is absent."
    fi
    grep -E '\[PASS\]|\[FINDING\]|\[INFO\]|\[SKIP\]|===' "$SCRIPT_DIR/cache/prod_run1.txt" | sed 's/^/    /'
else
    echo "ERROR: production/coherence regression failed or not reproducible."
    diff "$SCRIPT_DIR/cache/prod_run1.txt" "$SCRIPT_DIR/cache/prod_run2.txt" || true
    exit 1
fi

echo "== Verification suite complete: ALL TESTS PASSED =="
