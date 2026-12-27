#!/usr/bin/env bash
# install-archi.sh — IDEMPOTENT install/verify of the OFFICIAL Archi 5.8.0.
# Skips (exit 0) when a compatible 5.8.0 install is already present.
# /opt/archi is SYSTEM-WIDE: this script must only run AFTER explicit Clarify
# approval that covers system-wide changes + the needed privileges.
# IMPLEMENTED from the verified procedure; NOT independently executed here.
# Honesty: the exact official 5.8.0 download URL is taken from the authoritative
# download page at execution time — NOT invented here. If Archi is missing and
# no verified official artifact/approval is available, this FAILS FAST (exit 3)
# rather than substituting a third-party/fork build.
set -euo pipefail
ARCHI="/opt/archi/Archi"
log() { printf '[install-archi] %s\n' "$*"; }

if [ -x "$ARCHI" ]; then
  ver=$(ls /opt/archi/plugins 2>/dev/null | grep -oE 'com\.archimatetool\.core_5\.8\.0' | head -1)
  if [ -n "$ver" ]; then log "Archi 5.8.0 already present and compatible; skipping (idempotent)."; exit 0; fi
  log "Archi present but version != 5.8.0; refusing to overwrite (manual review required)."; exit 2
fi

log "Archi not found. To install the OFFICIAL 5.8.0, obtain the verified artifact from the"
log "authoritative source (https://www.archimatetool.com/download/) and install to /opt/archi"
log "with the privileges the Clarify approval covers. This script does NOT invent a URL/artifact."
log "Required (approved) steps example: download official 5.8.0 -> unpack to /opt -> chmod +x /opt/archi/Archi."
exit 3