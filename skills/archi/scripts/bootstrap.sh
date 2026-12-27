#!/usr/bin/env bash
# bootstrap.sh — SINGLE deterministic POST-APPROVAL entry point.
# The agent obtains approval via the native Clarify tool (one request for the
# complete known plan) BEFORE invoking this script; bootstrap.sh does NOT call
# Clarify and is NON-INTERACTIVE after approval. It executes only the stages the
# detected environment requires, builds ONCE (never between verification runs),
# never runs build and verification concurrently, and is IDEMPOTENT.
# Exit-0-on-error: the Archi CLI returns 0 even when a script throws, so this
# script detects failure via output markers, artifact existence/content, model
# persistence and functional postconditions — NOT exit code alone.
# IMPLEMENTED from the verified procedure; NOT independently executed here.
# CLEAN-ENV NOTE: do NOT uninstall/overwrite/damage the working install to
# simulate a clean environment. Clean-install reproduction needs an isolated env
# (with approval); if not available, it remains UNVERIFIED/BLOCKED — report it,
# preserve the current working state, and do not declare completion.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHECK="$SCRIPT_DIR/check-prerequisites.sh"
INSTALL_ARCHI="$SCRIPT_DIR/install-archi.sh"
INSTALL_JARCHI="$SCRIPT_DIR/install-jarchi.sh"
VERIFY_ALL="$SCRIPT_DIR/verify-all.sh"
log() { printf '[bootstrap] %s\n' "$*"; }

log "Stage 1/3: prerequisite detection (read-only)..."
if "$CHECK"; then
  log "Prerequisites READY; skipping installs. Running verification (build once)..."
  "$VERIFY_ALL" && { log "DONE: verification PASS."; exit 0; } || { log "DONE: verification FAIL (see evidence)."; exit 1; }
fi

log "Prerequisites NEEDS_ATTENTION. The agent must present the required changes via Clarify"
log "(one request, complete known plan) and obtain explicit approval BEFORE re-running this"
log "script with the approved stages. This script does not proceed on a declined/timeout."
log "Required changes are listed by check-prerequisites.sh (PROBLEM lines) above."

exit 7  # 7 = awaiting Clarify approval / not authorized to install yet