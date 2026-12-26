#!/usr/bin/env bash
# check-prerequisites.sh — deterministic operational prerequisite probe.
# Does not download, build, install or write models. Provider help can refresh
# Archi's Eclipse/OSGi runtime cache; use a copy-isolated probe for read-only audits.
# Prints machine-readable key=value lines + RESULT/exit code.
# Exit 0 = READY (required set satisfied); non-zero = NEEDS_ATTENTION (with reasons).
#
# Effective profile baseline: Archi 5.12.1 at /opt/archi/Archi (app id
# com.archimatetool.commandline.app), jArchi 1.12.0 bundles in ~/.archi/dropins,
# Xvfb/xvfb-run for headless (SWT/GTK needs a display; xvfb-run -a works with
# DISPLAY unset), script.runScript provider registration via --help, and the
# CommonJS root ~/Documents/Archi/scripts.
set -u
ARCHI="/opt/archi/Archi"
APP="com.archimatetool.commandline.app"
DROPINS="${HOME}/.archi/dropins"
CJROOT="${HOME}/Documents/Archi/scripts"
issues=0
kv()  { printf '%s=%s\n' "$1" "$2"; }
fail(){ printf 'PROBLEM: %s\n' "$1"; issues=$((issues+1)); }

# --- Archi executable + version (no --version option; read installed plugins) ---
if [ -x "$ARCHI" ]; then
  kv archi_path "$ARCHI"; kv archi_present yes
  shopt -s nullglob
  cli_bundles=("${ARCHI%/*}"/plugins/com.archimatetool.commandline_*.jar)
  shopt -u nullglob
  ver=
  if [[ ${#cli_bundles[@]} == 1 && ${cli_bundles[0]##*/} =~ ^com\.archimatetool\.commandline_([0-9]+\.[0-9]+\.[0-9]+)\.[0-9]+\.jar$ ]]; then
    ver=${BASH_REMATCH[1]}
  fi
  kv archi_version "${ver:-unknown}"
  case "$ver" in
    5.12.1) kv archi_compatible yes ;;
    "")    kv archi_compatible unknown; fail "Cannot establish Archi version from exactly one native CLI bundle" ;;
    *)     kv archi_compatible no; fail "Archi present but version != 5.12.1 (found $ver)" ;;
  esac
else
  kv archi_present no; fail "Archi executable not found at $ARCHI"
fi

# --- jArchi bundles in dropins ---
main_jar="$DROPINS/com.archimatetool.script.jar"
cli_jar="$DROPINS/com.archimatetool.script.commandline.jar"
if [ -f "$main_jar" ] && [ -f "$cli_jar" ]; then
  kv jarchi_present yes
  kv jarchi_main_sha256 "$(sha256sum "$main_jar" | cut -d' ' -f1)"
else
  kv jarchi_present no; fail "jArchi bundles not both present in $DROPINS"
fi

# --- Headless capability (Xvfb) ---
if command -v xvfb-run >/dev/null 2>&1; then kv xvfb_run yes; else kv xvfb_run no; fail "xvfb-run not found (headless execution needs it)"; fi

# --- CommonJS root (jArchi 1.12 needs it) ---
if [ -d "$CJROOT" ]; then kv commonjs_root yes; else kv commonjs_root no; fail "CommonJS root missing: $CJROOT (create it; jArchi 1.12 requires it)"; fi

# --- script.runScript provider registration (headless via xvfb-run -a; DISPLAY may be unset) ---
if [ -x "$ARCHI" ] && command -v xvfb-run >/dev/null 2>&1; then
  if out=$(xvfb-run -a "$ARCHI" -application "$APP" -consoleLog -nosplash --help 2>&1); then
    if printf '%s' "$out" | grep -q 'script.runScript'; then kv script_runScript yes; else kv script_runScript no; fail "script.runScript provider not registered (jArchi provider missing/incompatible)"; fi
  else
    kv script_runScript unknown; fail "could not query --help headless (xvfb/provider issue)"
  fi
else
  kv script_runScript unknown; fail "cannot query provider (Archi or xvfb-run missing)"
fi

if [ "$issues" -eq 0 ]; then
  kv summary READY
  printf "RESULT: PASS (all required prerequisites present and functional)\n"
  exit 0
else
  kv summary NEEDS_ATTENTION
  printf "RESULT: FAIL (%d problem(s); present changes to Clarify before any install)\n" "$issues"
  exit 1
fi