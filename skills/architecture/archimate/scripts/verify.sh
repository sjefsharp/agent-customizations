#!/usr/bin/env bash
#
# verify.sh — ArchiMate semantic verification entry point.
# Runs verify_suite.py (semantic catalog/engine/viewpoint cases), the model-level
# validation demo, and the production/coherence regression (verify_production.py).
#
# Contracts (reported explicitly; never collapsed into a bare PASS):
#   FULL COVERAGE      every mandatory check passes:
#                      - verify_suite: all cases pass (it exits non-zero otherwise)
#                      - validate_model_demo: passes and is reproducible
#                      - production regression: 22/22 when a manifest is supplied;
#                        without a manifest it is 7 synthetic checks + 15 SKIP, so
#                        full coverage is NOT established.
#   REPRODUCIBILITY    two clean equivalent runs (run1 == run2 byte-for-byte).
#   Skipped/unverified material checks never imply full acceptance.
#
# Usage:
#   verify.sh [--manifest <path>]          # synthetic 7/7 + 15 SKIP (partial)
#   verify.sh --full --manifest <path>     # full coverage 22/22 + reproducibility
#   verify.sh --require-manifest           # CI mode: fail if no manifest
# Env: ARCHIMATE_MANIFEST overrides --manifest.
#
# Exit: 0 only under --full with manifest when full coverage AND reproducibility
#       hold; nonzero otherwise. Technical results only — does not grant
#       acceptance, independent review, human approval, or merge eligibility.
set -uo pipefail

usage() {
  cat <<'EOF'
Usage: verify.sh [--manifest <path>] [--full] [--require-manifest] [--help]
  --manifest <path>   AI News Bulletin approved manifest JSON (for 22/22 full coverage)
  --full              require full coverage (manifest mandatory, two clean runs)
  --require-manifest  CI mode: fail if no manifest is configured
EOF
}
case "${1:-}" in -h|--help) usage; exit 0;; esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUITE="$SCRIPT_DIR/verify_suite.py"

MANIFEST=""
FULL_MODE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --manifest)
      if [ "$#" -lt 2 ] || [[ "$2" == -* ]] || [ -z "$2" ]; then
        echo "ERROR: --manifest requires a path" >&2
        exit 2
      fi
      MANIFEST="$2"; shift 2;;
    --manifest=*)
      MANIFEST="${1#--manifest=}"
      if [ -z "$MANIFEST" ]; then
        echo "ERROR: --manifest requires a path" >&2
        exit 2
      fi
      shift;;
    --full|-f) FULL_MODE=1; shift;;
    --require-manifest) FULL_MODE=1; shift;;
    *) echo "ERROR: unknown option $1" >&2; usage >&2; exit 2;;
  esac
done
MANIFEST="${ARCHIMATE_MANIFEST:-$MANIFEST}"
if [ "$FULL_MODE" -eq 1 ] && [ -z "$MANIFEST" ]; then
  echo "ERROR: --full/--require-manifest requires --manifest (or ARCHIMATE_MANIFEST)" >&2
  exit 2
fi

RUN1="$SCRIPT_DIR/cache/verify_run1.json"
RUN2="$SCRIPT_DIR/cache/verify_run2.json"
mkdir -p "$SCRIPT_DIR/cache"

RESULT_FILE="$SCRIPT_DIR/cache/verify.result.txt"
: > "$RESULT_FILE"
note() { echo "$*" | tee -a "$RESULT_FILE"; }

echo "== ArchiMate semantic verification suite =="
note "== ArchiMate semantic verification suite =="
echo "Suite: $SUITE"

fail=0

# --- Run 1 (full-coverage base) ---
echo "--- Run 1 (full-coverage base) ---"
python3 "$SUITE" --out "$RUN1" > /dev/null; RC1=$?
echo "Run 1 exit: $RC1"
if [ "$RC1" -ne 0 ]; then
  note "Run 1: verify_suite FAILED (exit $RC1)"; fail=1
fi

# --- Run 2 (reproducibility) ---
echo "--- Run 2 (reproducibility) ---"
python3 "$SUITE" --out "$RUN2" > /dev/null; RC2=$?
echo "Run 2 exit: $RC2"
if [ "$RC2" -ne 0 ]; then fail=1; fi

REPRO_SUITE=0
if [ "$RC1" -eq 0 ] && [ "$RC2" -eq 0 ] && diff -q "$RUN1" "$RUN2" >/dev/null 2>&1; then
  REPRO_SUITE=1
  echo "REPRODUCIBLE: run1 and run2 identical."
else
  echo "REPRODUCIBILITY: run1/run2 differ or a run failed."
  diff "$RUN1" "$RUN2" || true
  fail=1
fi

# --- Model-level semantic validation demo (twice) ---
echo "== Model-level semantic validation (invalid/valid models, derivations, impact) =="
set +e
python3 "$SCRIPT_DIR/validate_model_demo.py" > "$SCRIPT_DIR/cache/semval_run1.txt" 2>&1; MV1=$?
python3 "$SCRIPT_DIR/validate_model_demo.py" > "$SCRIPT_DIR/cache/semval_run2.txt" 2>&1; MV2=$?
set -e
REPRO_MV=0
if [ "$MV1" -eq 0 ] && [ "$MV2" -eq 0 ] && diff -q "$SCRIPT_DIR/cache/semval_run1.txt" "$SCRIPT_DIR/cache/semval_run2.txt" >/dev/null 2>&1; then
  REPRO_MV=1
  echo "Model-validation: ALL PASS and reproducible."
else
  echo "Model-validation: FAILED or not reproducible."
  fail=1
fi

# --- Production validator / fixture-coherence regression ---
echo "== Production validator / fixture-coherence regression =="
set +e
if [ -n "$MANIFEST" ]; then
  python3 "$SCRIPT_DIR/verify_production.py" --manifest "$MANIFEST" \
    > "$SCRIPT_DIR/cache/prod_run1.txt" 2>&1; P1=$?
  python3 "$SCRIPT_DIR/verify_production.py" --manifest "$MANIFEST" \
    > "$SCRIPT_DIR/cache/prod_run2.txt" 2>&1; P2=$?
else
  python3 "$SCRIPT_DIR/verify_production.py" \
    > "$SCRIPT_DIR/cache/prod_run1.txt" 2>&1; P1=$?
  python3 "$SCRIPT_DIR/verify_production.py" \
    > "$SCRIPT_DIR/cache/prod_run2.txt" 2>&1; P2=$?
fi
set -e
REPRO_PROD=0
if [ "$P1" -eq 0 ] && [ "$P2" -eq 0 ] && diff -q "$SCRIPT_DIR/cache/prod_run1.txt" "$SCRIPT_DIR/cache/prod_run2.txt" >/dev/null 2>&1; then
  REPRO_PROD=1
else
  echo "Production regression: FAILED or not reproducible."
  diff "$SCRIPT_DIR/cache/prod_run1.txt" "$SCRIPT_DIR/cache/prod_run2.txt" || true
  fail=1
fi

PROD_FULL=0
if [ -n "$MANIFEST" ]; then
  if [ "$P1" -eq 0 ] && [ "$P2" -eq 0 ]; then
    note "Production/coherence: ALL PASS (22 checks incl. 15 fixture checks) and reproducible."
    PROD_FULL=1
  fi
else
  note "Production/coherence: synthetic 7/7 PASS; 15 fixture checks SKIPPED (manifest not configured)."
  echo "  [CI] For the full 22-check gate, run: verify.sh --full --manifest <manifest>"
fi

# --- Verdict ---
SUITE_OK=0
[ "$RC1" -eq 0 ] && [ "$RC2" -eq 0 ] && [ "$REPRO_SUITE" -eq 1 ] && SUITE_OK=1
MV_OK=0
[ "$MV1" -eq 0 ] && [ "$MV2" -eq 0 ] && [ "$REPRO_MV" -eq 1 ] && MV_OK=1

FULL_COVERAGE=0
REPRODUCIBILITY=0
if [ "$SUITE_OK" -eq 1 ] && [ "$MV_OK" -eq 1 ] && [ "$PROD_FULL" -eq 1 ]; then
  FULL_COVERAGE=1
fi
if [ "$SUITE_OK" -eq 1 ] && [ "$MV_OK" -eq 1 ] && [ "$REPRO_PROD" -eq 1 ]; then
  REPRODUCIBILITY=1
fi

echo "============================================================"
echo " CONTRACT: FULL COVERAGE: $([ "$FULL_COVERAGE" -eq 1 ] && echo YES || echo NO)"
echo " REPRODUCIBILITY: $([ "$REPRODUCIBILITY" -eq 1 ] && echo YES || echo NO)"
echo " RESULT: $([ "$FULL_COVERAGE" -eq 1 ] && echo "FULL ACCEPTANCE CANDIDATE" || echo "PARTIAL — NOT FULL ACCEPTANCE")"
echo " RESULT: TECHNICAL RESULTS ONLY — independent review, human approval and merge eligibility are separate"
if [ "$FULL_MODE" -eq 1 ]; then
  if [ "$FULL_COVERAGE" -eq 1 ] && [ "$REPRODUCIBILITY" -eq 1 ] && [ "$fail" -eq 0 ]; then
    echo "== Verification suite complete: FULL COVERAGE + REPRODUCIBLE =="
    exit 0
  else
    echo "== Verification suite complete: FULL COVERAGE NOT ESTABLISHED =="
    exit 1
  fi
else
  if [ "$fail" -eq 0 ]; then
    echo "== Verification suite complete: SYNTHETIC PARTIAL (no manifest) =="
    echo "  Full coverage NOT implied: 15/22 production fixture checks skipped without a manifest."
    exit 0
  else
    echo "== Verification suite complete: SYNTHETIC PARTIAL FAILED =="
    exit 1
  fi
fi
