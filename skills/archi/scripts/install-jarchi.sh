#!/usr/bin/env bash
# install-jarchi.sh — IDEMPOTENT build-from-pinned-source + install of jArchi 1.12.0
# to ~/.archi/dropins, wrapping the VERIFIED build-jarchi.sh procedure.
# Requires Archi 5.8.0 installed (for the 208 platform JARs). Run AFTER Clarify
# approval for build/install. Skips (exit 0) when compatible jArchi is present.
# IMPLEMENTED from the verified procedure; NOT independently executed here.
# Known limitations preserved (do not weaken): 3-arg createElement no-relocate;
# children("connection")/.relationship 0/none; delete(false/true) diagram-only;
# CLI exit 0 on throw (detect via output/model); build not byte-identical.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMMIT="9d9fe22f203561a7d24732fd90ea8fb71ee0328b"
DROPINS="${HOME}/.archi/dropins"
CJROOT="${HOME}/Documents/Archi/scripts"
# Build tooling ships with the skill (scripts/build-jarchi.sh + scripts/deps/); the
# source it builds is pinned to github.com/archimatetool/archi-scripting-plugin @ $COMMIT.
BUILD_JARCHI="$SCRIPT_DIR/build-jarchi.sh"
log() { printf '[install-jarchi] %s\n' "$*"; }

# Idempotency: compatible jArchi present?
if [ -f "$DROPINS/com.archimatetool.script.jar" ] && [ -f "$DROPINS/com.archimatetool.script.commandline.jar" ]; then
  log "jArchi bundles present in $DROPINS; skipping rebuild/install (idempotent)."; exit 0
fi

# Preconditions: Archi 5.8.0 (platform JARs) and the verified build script.
if [ ! -x "/opt/archi/Archi" ]; then log "Archi 5.8.0 not present; run install-archi.sh first (or approve it)."; exit 4; fi
if [ ! -x "$BUILD_JARCHI" ]; then log "build-jarchi.sh not found at $BUILD_JARCHI;"; exit 5; fi

# Pinned source checkout (do not substitute forks/binaries).
SRC="${HOME}/src/archi-scripting-plugin"
if [ ! -d "$SRC/.git" ]; then
  log "Pinned source not checked out at $SRC; clone official repo and checkout $COMMIT first."
  log "  git clone https://github.com/archimatetool/archi-scripting-plugin $SRC && git -C $SRC checkout $COMMIT"
  exit 6
fi
HEAD_VER=$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo missing)
if [ "$HEAD_VER" != "$COMMIT" ]; then
  log "Pinned source HEAD=$HEAD_VER != $COMMIT; refusing to build the wrong version."
  exit 6
fi

log "Building jArchi 1.12.0 @ $COMMIT via verified build-jarchi.sh (build ONCE)..."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
"$BUILD_JARCHI" "$SRC" "$stage"

# Ensure CommonJS root, then install both bundles to per-user dropins (back up first).
# First-time installation: create dropins if it does not exist (install(1) does not).
DROPINS_EXISTED=no; [ -d "$DROPINS" ] && DROPINS_EXISTED=yes
mkdir -p "$CJROOT" "$DROPINS" || { log "ERROR: cannot create $CJROOT/$DROPINS"; exit 1; }
if [ "$DROPINS_EXISTED" = "yes" ]; then
  cp -a "$DROPINS" "${DROPINS}.backup.$(date +%s)" 2>/dev/null || true
fi
install -m 0644 "$stage"/*.jar "$DROPINS"/
log "Installed jArchi bundles to $DROPINS. Verify script.runScript headless:"
log "  xvfb-run -a /opt/archi/Archi -application com.archimatetool.commandline.app -consoleLog -nosplash --help | grep script.runScript"
exit 0