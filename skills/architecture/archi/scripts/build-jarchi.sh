#!/usr/bin/env bash
#
# build-jarchi.sh — build jArchi 1.12.0 from the official source tree (MIT licence)
# into OSGi plug-in bundles installable into Archi's dropins folder.
#
# No new system dependencies: javac (system JDK) + the 208 Archi platform JARs in
# /opt/archi/plugins + the bundled GraalJS libs shipped in the source tree.
#
# Output: <staging>/com.archimatetool.script.jar            (main bundle, GraalJS engine)
#         <staging>/com.archimatetool.script.commandline.jar (script.runScript provider)
#
# The premium module (donor-only example content) is intentionally excluded.
#
# Provenance: verified copy of cache/scratch/jarchi-build/build-jarchi.sh (session artifact),
# now living in this skill's scripts/ so the installation chain is self-contained. Builds
# github.com/archimatetool/archi-scripting-plugin @ 9d9fe22f203561a7d24732fd90ea8fb71ee0328b
# (jArchi 1.12.0, MIT). Resolves commons-cli via $SCRIPT_DIR/deps/ (shipped with this skill)
# and the 208 Archi platform JARs from /opt/archi/plugins (the Archi install, not scratch).

set -euo pipefail
[ "$#" -eq 2 ] || { echo "usage: build-jarchi.sh <repo-dir> <new-staging-dir>" >&2; exit 2; }

REPO_INPUT="$1"
STAGE_INPUT="$2"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PLATFORM_ROOT="/opt/archi/plugins"
MAIN_LIB="$REPO_INPUT/com.archimatetool.script/lib"
MAIN_SRC="$REPO_INPUT/com.archimatetool.script/src"
CMD_SRC="$REPO_INPUT/com.archimatetool.script.commandline/src"
MAIN_MAN="$REPO_INPUT/com.archimatetool.script/META-INF/MANIFEST.MF"
CMD_MAN="$REPO_INPUT/com.archimatetool.script.commandline/META-INF/MANIFEST.MF"
COMMONS_CLI="$SCRIPT_DIR/deps/commons-cli-1.5.0.jar"
PIN="9d9fe22f203561a7d24732fd90ea8fb71ee0328b"

# Validate canonical paths and every source/build dependency before creating or
# changing staging. A caller-owned checkout or pre-existing stage is read-only.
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
case "$REPO_INPUT" in /*) : ;; *) echo "REFUSING: REPO must be an absolute canonical path" >&2; exit 2;; esac
canonical_no_links "$REPO_INPUT" || { echo "REFUSING: REPO contains a path alias or symlink: $REPO_INPUT" >&2; exit 2; }
REPO="$(realpath -e -- "$REPO_INPUT" 2>/dev/null)" || { echo "REFUSING: source checkout does not exist: $REPO_INPUT" >&2; exit 2; }
[ -d "$REPO" ] || { echo "REFUSING: REPO is not a directory: $REPO" >&2; exit 2; }
HEAD="$(git -C "$REPO" rev-parse HEAD 2>/dev/null)" || { echo "REFUSING: REPO is not a Git checkout" >&2; exit 2; }
[ "$HEAD" = "$PIN" ] || { echo "REFUSING: REPO HEAD=$HEAD is not pinned $PIN" >&2; exit 2; }
[ -z "$(git -C "$REPO" status --porcelain --untracked-files=all 2>/dev/null)" ] || {
  echo "REFUSING: source checkout is dirty; it will not be modified" >&2; exit 2; }
case "$STAGE_INPUT" in /*) : ;; *) echo "REFUSING: STAGE must be an absolute new child path" >&2; exit 2;; esac
canonical_no_links "$STAGE_INPUT" || { echo "REFUSING: STAGE contains a path alias or symlink: $STAGE_INPUT" >&2; exit 2; }
STAGE_PARENT="$(dirname "$STAGE_INPUT")"
[ -d "$STAGE_PARENT" ] || { echo "REFUSING: staging parent does not exist: $STAGE_PARENT" >&2; exit 2; }
[ -w "$STAGE_PARENT" ] || { echo "REFUSING: staging parent is not writable: $STAGE_PARENT" >&2; exit 2; }
STAGE_PARENT_REAL="$(realpath -e -- "$STAGE_PARENT")" || { echo "REFUSING: cannot canonicalize staging parent" >&2; exit 2; }
[ "$STAGE_PARENT_REAL" = "$STAGE_PARENT" ] || { echo "REFUSING: staging parent is not canonical: $STAGE_PARENT" >&2; exit 2; }
[ ! -e "$STAGE_INPUT" ] && [ ! -L "$STAGE_INPUT" ] || {
  echo "REFUSING: staging destination already exists; caller-owned paths are never adopted or deleted: $STAGE_INPUT" >&2; exit 2; }
[ -d "$MAIN_SRC" ] && [ -d "$CMD_SRC" ] && [ -d "$MAIN_LIB" ] \
  && [ -s "$MAIN_MAN" ] && [ -s "$CMD_MAN" ] && [ -s "$COMMONS_CLI" ] || {
  echo "ERROR: pinned source/resources are incomplete; no staging was created" >&2; exit 2; }
for path in \
  "$REPO/com.archimatetool.script/img" \
  "$REPO/com.archimatetool.script/templates" \
  "$REPO/com.archimatetool.script/js" \
  "$REPO/com.archimatetool.script/help"; do
  [ -d "$path" ] || { echo "ERROR: pinned source directory is missing: $path; no staging was created" >&2; exit 2; }
done
for path in \
  "$REPO/com.archimatetool.script/plugin.xml" \
  "$REPO/com.archimatetool.script/plugin.properties" \
  "$REPO/com.archimatetool.script/LICENSE.txt" \
  "$REPO/com.archimatetool.script.commandline/plugin.xml" \
  "$REPO/com.archimatetool.script.commandline/LICENSE.txt" \
  "$CMD_SRC/com/archimatetool/script/commandline/messages.properties"; do
  [ -s "$path" ] || { echo "ERROR: pinned source file is missing or empty: $path; no staging was created" >&2; exit 2; }
done
[ -f "$REPO/com.archimatetool.script.commandline/plugin.properties" ] || {
  echo "ERROR: pinned source plugin.properties is missing; no staging was created" >&2; exit 2; }
[ -d "$PLATFORM_ROOT" ] || { echo "ERROR: Archi platform JARs are unavailable at $PLATFORM_ROOT; no staging was created" >&2; exit 2; }
PLATFORM=$(find "$PLATFORM_ROOT" -type f -name '*.jar' -print | sort | tr '\n' ':')
[ -n "$PLATFORM" ] || { echo "ERROR: no Archi platform JARs found; no staging was created" >&2; exit 2; }
MAIN_LIBS=$(find "$MAIN_LIB" -maxdepth 1 -type f -name '*.jar' -print | sort | tr '\n' ':')
[ -n "$MAIN_LIBS" ] || { echo "ERROR: no jArchi library jars in pinned source; no staging was created" >&2; exit 2; }
for tool in javac jar find sort tr tail cp grep ls wc realpath stat id git; do
  command -v "$tool" >/dev/null 2>&1 || { echo "ERROR: required command not found: $tool; no staging was created" >&2; exit 2; }
done
STAGE_PARENT_OWNER=$(stat -c '%u:%a' -- "$STAGE_PARENT") || { echo "ERROR: cannot inspect staging parent; no staging was created" >&2; exit 2; }
[ "$STAGE_PARENT_OWNER" = "$(id -u):700" ] || {
  echo "REFUSING: staging parent must be an invocation-owned directory with mode 700 (owner/mode=$STAGE_PARENT_OWNER); no staging was created" >&2; exit 2; }

# STAGE is now an exclusively created invocation-owned output directory.
mkdir -m 700 -- "$STAGE_INPUT" || { echo "ERROR: cannot exclusively create staging directory" >&2; exit 1; }
STAGE="$(realpath -e -- "$STAGE_INPUT")" || { echo "ERROR: cannot canonicalize owned staging directory" >&2; exit 1; }
case "$STAGE" in "$STAGE_PARENT_REAL"/*) : ;; *) echo "ERROR: staging escaped its parent" >&2; exit 2;; esac
mkdir -m 700 -- "$STAGE/build"
MAIN_CP="${PLATFORM}${MAIN_LIBS}"
CMD_CP="${PLATFORM}${MAIN_LIBS}$STAGE/build/main_classes:${COMMONS_CLI}"


echo "== Compiling com.archimatetool.script (main, 95 sources) =="
javac --release 21 -d "$STAGE/build/main_classes" -cp "$MAIN_CP" $(find "$MAIN_SRC" -name '*.java') 2>&1 | tail -20
echo "   main classes: $(find "$STAGE/build/main_classes" -name '*.class' | wc -l)"
# Copy NLS message bundles (resources) so they are packaged into the inner jar.
( cd "$MAIN_SRC" && find . -name 'messages.properties' -exec cp --parents {} "$STAGE/build/main_classes/" \; )

# classes jar referenced by the bundle manifest (Bundle-ClassPath: com.archimatetool.script.jar)
jar cf "$STAGE/build/com.archimatetool.script.jar" -C "$STAGE/build/main_classes" .

echo "== Assembling main bundle (directory-bundle contents, JAR-wrapped) =="
mkdir -p "$STAGE/build/main/META-INF"
cp "$MAIN_MAN" "$STAGE/build/main/META-INF/MANIFEST.MF"
cp "$REPO/com.archimatetool.script/plugin.xml" "$REPO/com.archimatetool.script/plugin.properties" \
   "$REPO/com.archimatetool.script/LICENSE.txt" "$STAGE/build/main/"
cp -r "$REPO/com.archimatetool.script/img" "$REPO/com.archimatetool.script/templates" \
      "$REPO/com.archimatetool.script/js" "$REPO/com.archimatetool.script/help" \
      "$REPO/com.archimatetool.script/lib" "$STAGE/build/main/"
cp "$STAGE/build/com.archimatetool.script.jar" "$STAGE/build/main/"
# Package main as a JAR bundle using its OSGi manifest (Bundle-ClassPath resolves
# com.archimatetool.script.jar and lib/*.jar inside the jar). Drop the directory-only
# Eclipse-BundleShape header since it is now a jar bundle.
grep -v 'Eclipse-BundleShape: dir' "$MAIN_MAN" > "$STAGE/build/main/META-INF/MANIFEST.JAR.MF"
jar cfm "$STAGE/com.archimatetool.script.jar" "$STAGE/build/main/META-INF/MANIFEST.JAR.MF" -C "$STAGE/build/main" .

echo "== Compiling com.archimatetool.script.commandline (script.runScript provider) =="
javac --release 21 -d "$STAGE/build/cmd_classes" \
      -cp "$CMD_CP" \
      $(find "$CMD_SRC" -name '*.java') 2>&1 | tail -20
echo "   commandline classes: $(find "$STAGE/build/cmd_classes" -name '*.class' | wc -l)"

mkdir -p "$STAGE/build/cmd/META-INF"
# Add commons-cli to the bundle classpath so it resolves at runtime (bundled here).
cp "$CMD_MAN" "$STAGE/build/cmd/META-INF/MANIFEST.MF"
printf 'Bundle-ClassPath: .,commons-cli.jar\n' >> "$STAGE/build/cmd/META-INF/MANIFEST.MF"
cp "$REPO/com.archimatetool.script.commandline/plugin.xml" \
   "$REPO/com.archimatetool.script.commandline/plugin.properties" \
   "$REPO/com.archimatetool.script.commandline/LICENSE.txt" "$STAGE/build/cmd/"
cp "$COMMONS_CLI" "$STAGE/build/cmd/commons-cli.jar"
cp -r "$STAGE/build/cmd_classes/." "$STAGE/build/cmd/"
# Copy the commandline NLS message bundle (resource) so CLI messages resolve.
mkdir -p "$STAGE/build/cmd/com/archimatetool/script/commandline"
cp "$CMD_SRC/com/archimatetool/script/commandline/messages.properties" \
   "$STAGE/build/cmd/com/archimatetool/script/commandline/messages.properties"
jar cfm "$STAGE/com.archimatetool.script.commandline.jar" "$STAGE/build/cmd/META-INF/MANIFEST.MF" -C "$STAGE/build/cmd" .

echo "== Built bundles =="
ls -la "$STAGE"/*.jar
echo "OK"