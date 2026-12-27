#!/usr/bin/env bash
# install-jarchi.sh — build the pinned upstream jArchi bundles and install them
# into the selected user profile without adopting or overwriting caller data.
# Run only after explicit approval for compilation and installation.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
BUILD_JARCHI="$SCRIPT_DIR/build-jarchi.sh"
COMMIT="9d9fe22f203561a7d24732fd90ea8fb71ee0328b"
ARCHI="${ARCHI:-/opt/archi/Archi}"
HOME_INPUT="${HOME:-}"
TMP_BASE="${TMPDIR:-/tmp}"

log() { printf '[install-jarchi] %s\n' "$*"; }
refuse() { log "REFUSING: $*" >&2; exit 2; }

valid_bundle_pair() {
  python3 - "$1" "$2" <<'PY'
import io, os, sys, zipfile
main_path, commandline_path = sys.argv[1:]
expected = ((main_path, "com.archimatetool.script"),
            (commandline_path, "com.archimatetool.script.commandline"))
def fail(message):
    print(f"[install-jarchi] existing bundle pair invalid: {message}", file=sys.stderr)
    raise SystemExit(1)
versions = []
for path, symbolic_name in expected:
    if os.path.islink(path) or not os.path.isfile(path):
        fail(f"missing, non-regular, or symlinked bundle: {path}")
    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                fail(f"CRC failure in {path}: {bad_member}")
            names = set(archive.namelist())
            if "META-INF/MANIFEST.MF" not in names or "plugin.xml" not in names:
                fail(f"required OSGi metadata missing from {path}")
            raw_manifest = archive.read("META-INF/MANIFEST.MF").decode("utf-8")
            logical = []
            for line in raw_manifest.splitlines():
                if line.startswith(" ") and logical:
                    logical[-1] += line[1:]
                else:
                    logical.append(line)
            headers = {}
            for line in logical:
                if ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
            actual_name = headers.get("bundle-symbolicname", "").split(";", 1)[0].strip()
            version = headers.get("bundle-version", "")
            if actual_name != symbolic_name:
                fail(f"{path} declares Bundle-SymbolicName={actual_name!r}, expected {symbolic_name!r}")
            if version.split(".")[:3] != ["1", "12", "0"]:
                fail(f"{path} declares incompatible Bundle-Version={version!r}, expected 1.12.0.x")
            versions.append(version)
            classpath = [part.strip() for part in headers.get("bundle-classpath", "").split(",") if part.strip()]
            if not classpath:
                fail(f"Bundle-ClassPath is missing from {path}")
            for entry in classpath:
                if entry != "." and entry not in names:
                    fail(f"Bundle-ClassPath entry {entry!r} is missing from {path}")
            if symbolic_name == "com.archimatetool.script":
                if "com.archimatetool.script.jar" not in classpath:
                    fail(f"main bundle classpath omits its nested class JAR: {path}")
                nested_name = "com.archimatetool.script.jar"
                if nested_name not in names:
                    fail(f"main bundle's nested class JAR is missing: {path}")
                with zipfile.ZipFile(io.BytesIO(archive.read(nested_name))) as nested:
                    if nested.testzip() is not None:
                        fail(f"nested class JAR is corrupt: {path}")
            elif classpath != [".", "commons-cli.jar"]:
                fail(f"command-line Bundle-ClassPath={classpath!r}, expected ['.', 'commons-cli.jar']")
    except (OSError, UnicodeDecodeError, zipfile.BadZipFile, KeyError) as exc:
        fail(f"cannot read bundle {path}: {exc}")
if len(versions) != 2 or versions[0] != versions[1]:
    fail("bundle versions do not match")
PY
}

[ "$#" -eq 0 ] || refuse "this installer accepts no positional arguments"
for tool in realpath stat id git mktemp flock mkdir rmdir install cmp ln rm command sha256sum python3; do
  command -v "$tool" >/dev/null 2>&1 || refuse "required command not found before writes: $tool"
done
[ -x "$BUILD_JARCHI" ] && [ "$(realpath -e -- "$BUILD_JARCHI")" = "$BUILD_JARCHI" ] \
  || refuse "build-jarchi.sh is missing, non-executable, or aliased"
case "$HOME_INPUT" in /*) : ;; *) refuse "HOME must be an existing absolute canonical directory";; esac
[ -d "$HOME_INPUT" ] && [ "$(realpath -e -- "$HOME_INPUT")" = "$HOME_INPUT" ] \
  || refuse "HOME must be an existing canonical directory without symlink aliases"
[ "$(stat -c '%u' -- "$HOME_INPUT")" = "$(id -u)" ] \
  || refuse "HOME is not owned by the invoking user"

canonical_no_links() {
  local input="$1" current=/ part
  [ "$input" = "$(realpath -m -- "$input" 2>/dev/null)" ] || return 1
  IFS='/' read -r -a components <<< "${input#/}"
  for part in "${components[@]}"; do
    [ -n "$part" ] || continue
    current="${current%/}/$part"
    [ ! -L "$current" ] || return 1
  done
}
case "$TMP_BASE" in /*) : ;; *) refuse "TMPDIR must be an absolute canonical directory";; esac
canonical_no_links "$TMP_BASE" && [ -d "$TMP_BASE" ] || refuse "TMPDIR is missing, aliased, or symlinked"
TMP_BASE="$(realpath -e -- "$TMP_BASE")"
case "$ARCHI" in /*) : ;; *) refuse "ARCHI must be an absolute executable path";; esac
[ -x "$ARCHI" ] && [ "$(realpath -e -- "$ARCHI")" = "$ARCHI" ] \
  || refuse "canonical Archi executable is unavailable or aliased: $ARCHI"
PLATFORM_ROOT="$(dirname "$ARCHI")/plugins"
[ -d "$PLATFORM_ROOT" ] || refuse "Archi platform plug-ins are unavailable: $PLATFORM_ROOT"

ARCHI_HOME="$HOME_INPUT/.archi"
DROPINS="$ARCHI_HOME/dropins"
CJROOT="$HOME_INPUT/Documents/Archi/scripts"
for path in "$ARCHI_HOME" "$DROPINS" "$HOME_INPUT/Documents" "$HOME_INPUT/Documents/Archi" "$CJROOT"; do
  canonical_no_links "$path" || refuse "unsafe symlink or path alias: $path"
  if [ -e "$path" ]; then
    [ -d "$path" ] || refuse "expected directory but found a non-directory: $path"
    [ "$(stat -c '%u' -- "$path")" = "$(id -u)" ] || refuse "directory is not owned by the invoking user: $path"
  fi
done
if [ -e "$DROPINS/com.archimatetool.script.jar" ] || [ -L "$DROPINS/com.archimatetool.script.jar" ] \
   || [ -e "$DROPINS/com.archimatetool.script.commandline.jar" ] || [ -L "$DROPINS/com.archimatetool.script.commandline.jar" ]; then
  valid_bundle_pair "$DROPINS/com.archimatetool.script.jar" "$DROPINS/com.archimatetool.script.commandline.jar" \
    || refuse "pre-existing jArchi bundle pair is incomplete, incompatible, or corrupt; leaving it unchanged"
  log "validated jArchi 1.12.0 bundle pair is already present in $DROPINS; leaving the existing installation unchanged"
  exit 0
fi
# Build only in a fresh private root. No existing source checkout is used or
# modified; the clone is detached at the immutable upstream commit.
umask 077
INSTALL_ROOT="$(mktemp -d -- "$TMP_BASE/jarchi-install.XXXXXX")" || refuse "cannot create private build root"
[ "$(stat -c '%u:%a' -- "$INSTALL_ROOT")" = "$(id -u):700" ] || {
  rm -rf -- "$INSTALL_ROOT"
  refuse "temporary build root is not private"
}
INSTALL_COMPLETE=0
TMP_ONE=""; TMP_TWO=""; LINK_ONE=0; LINK_ONE_ID=""; LINK_TWO=0; LINK_TWO_ID=""
CREATED_DIRS=()
cleanup() {
  local rc=$? path
  if [ "$INSTALL_COMPLETE" -ne 1 ]; then
    if [ "$LINK_TWO" -eq 1 ] && [ -n "$LINK_TWO_ID" ] \
       && [ -f "$DROPINS/com.archimatetool.script.commandline.jar" ] \
       && [ ! -L "$DROPINS/com.archimatetool.script.commandline.jar" ] \
       && [ "$(stat -c '%d:%i' -- "$DROPINS/com.archimatetool.script.commandline.jar" 2>/dev/null || true)" = "$LINK_TWO_ID" ]; then
      rm -f -- "$DROPINS/com.archimatetool.script.commandline.jar" || rc=1
    fi
    if [ "$LINK_ONE" -eq 1 ] && [ -n "$LINK_ONE_ID" ] \
       && [ -f "$DROPINS/com.archimatetool.script.jar" ] \
       && [ ! -L "$DROPINS/com.archimatetool.script.jar" ] \
       && [ "$(stat -c '%d:%i' -- "$DROPINS/com.archimatetool.script.jar" 2>/dev/null || true)" = "$LINK_ONE_ID" ]; then
      rm -f -- "$DROPINS/com.archimatetool.script.jar" || rc=1
    fi
    for ((i=${#CREATED_DIRS[@]}-1; i>=0; i--)); do
      rmdir -- "${CREATED_DIRS[$i]}" 2>/dev/null || true
    done
  fi
  [ -z "$TMP_ONE" ] || rm -f -- "$TMP_ONE" || rc=1
  [ -z "$TMP_TWO" ] || rm -f -- "$TMP_TWO" || rc=1
  if [ -n "${LOCK_HELD:-}" ]; then flock -u 9 || rc=1; exec 9>&-; fi
  rm -rf -- "$INSTALL_ROOT" || rc=1
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

SOURCE="$INSTALL_ROOT/source"
STAGE="$INSTALL_ROOT/stage"
git clone --quiet https://github.com/archimatetool/archi-scripting-plugin "$SOURCE" || refuse "upstream source clone failed"
git -C "$SOURCE" checkout --detach "$COMMIT" >/dev/null 2>&1 || refuse "could not select pinned upstream commit"
[ "$(git -C "$SOURCE" rev-parse HEAD)" = "$COMMIT" ] || refuse "source checkout did not match pinned commit $COMMIT"
[ -z "$(git -C "$SOURCE" status --porcelain --untracked-files=all)" ] || refuse "fresh upstream checkout is not clean"
bash "$BUILD_JARCHI" "$SOURCE" "$STAGE"
for jar in com.archimatetool.script.jar com.archimatetool.script.commandline.jar; do
  [ -s "$STAGE/$jar" ] || refuse "build did not produce non-empty $jar"
done

# Lock the existing HOME directory inode (no lock file or config write). Recheck
# destinations under the lock so concurrent invocations cannot interleave.
exec 9< "$HOME_INPUT" || refuse "cannot open HOME directory for install lock"
flock -w 60 9 || { exec 9>&-; refuse "timed out acquiring HOME install lock"; }
LOCK_HELD=1
for path in "$ARCHI_HOME" "$DROPINS" "$HOME_INPUT/Documents" "$HOME_INPUT/Documents/Archi" "$CJROOT"; do
  canonical_no_links "$path" || refuse "destination changed to an unsafe path during build: $path"
done
if [ -e "$DROPINS/com.archimatetool.script.jar" ] || [ -L "$DROPINS/com.archimatetool.script.jar" ] \
   || [ -e "$DROPINS/com.archimatetool.script.commandline.jar" ] || [ -L "$DROPINS/com.archimatetool.script.commandline.jar" ]; then
  valid_bundle_pair "$DROPINS/com.archimatetool.script.jar" "$DROPINS/com.archimatetool.script.commandline.jar" \
    || refuse "a concurrent invocation left an incomplete, incompatible, or corrupt bundle pair; preserving it unchanged"
  log "another invocation completed a valid jArchi 1.12.0 pair; preserving it unchanged"
  exit 0
fi

# Create only missing intended directories, without chmodding existing paths.
for path in "$ARCHI_HOME" "$DROPINS" "$HOME_INPUT/Documents" "$HOME_INPUT/Documents/Archi" "$CJROOT"; do
  if [ ! -d "$path" ]; then
    mkdir -m 700 -- "$path" || refuse "cannot create intended profile directory $path"
    CREATED_DIRS+=("$path")
  fi
done
TMP_ONE="$(mktemp -- "$DROPINS/.jarchi-install.XXXXXX")" || refuse "cannot create private temporary bundle in dropins"
TMP_TWO="$(mktemp -- "$DROPINS/.jarchi-install.XXXXXX")" || refuse "cannot create second private temporary bundle in dropins"
install -m 0644 -- "$STAGE/com.archimatetool.script.jar" "$TMP_ONE"
install -m 0644 -- "$STAGE/com.archimatetool.script.commandline.jar" "$TMP_TWO"
LINK_ONE_ID="$(stat -c '%d:%i' -- "$TMP_ONE")" || refuse "cannot identify the temporary main bundle before installation"
LINK_ONE=1
ln -- "$TMP_ONE" "$DROPINS/com.archimatetool.script.jar" || refuse "could not atomically create the main bundle without overwrite"
LINK_TWO_ID="$(stat -c '%d:%i' -- "$TMP_TWO")" || refuse "cannot identify the temporary command-line bundle before installation"
LINK_TWO=1
ln -- "$TMP_TWO" "$DROPINS/com.archimatetool.script.commandline.jar" || refuse "could not atomically create the command-line bundle without overwrite"
cmp -s -- "$STAGE/com.archimatetool.script.jar" "$DROPINS/com.archimatetool.script.jar" \
  && cmp -s -- "$STAGE/com.archimatetool.script.commandline.jar" "$DROPINS/com.archimatetool.script.commandline.jar" \
  || refuse "installed bundle content does not match the freshly built bundle"
INSTALL_COMPLETE=1
log "installed both pinned jArchi bundles into isolated/user-local dropins without replacing caller files"
log "effective profile HOME: $HOME_INPUT"
