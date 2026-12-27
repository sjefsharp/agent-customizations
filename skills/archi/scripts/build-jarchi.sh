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

REPO="${1:?usage: build-jarchi.sh <repo-dir> <staging-dir>}"
STAGE="${2:?}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLATFORM_JARS="/opt/archi/plugins/*.jar"
MAIN_LIB="$REPO/com.archimatetool.script/lib"
MAIN_SRC="$REPO/com.archimatetool.script/src"
CMD_SRC="$REPO/com.archimatetool.script.commandline/src"
MAIN_MAN="$REPO/com.archimatetool.script/META-INF/MANIFEST.MF"
CMD_MAN="$REPO/com.archimatetool.script.commandline/META-INF/MANIFEST.MF"

# Archi plugins include BOTH top-level JARs and directory bundles wrapping nested
# JARs (model/editor/canvas). Collect ALL jars recursively for the compile classpath.
PLATFORM=$(find /opt/archi/plugins -name '*.jar' | tr '\n' ':')

# Establish ownership before touching the staging directory. Never delete a
# non-empty directory that is not owned by a previous build-jarchi run.
# Canonical containment: reject symlinked REPO/STAGE (a symlinked empty stage
# can be accepted and written through, escaping containment).
for p in "$REPO" "$STAGE"; do
  if [ -L "$p" ]; then echo "REFUSING: symlink path $p" >&2; exit 1; fi
done
STAGE_MARKER="$STAGE/.build-jarchi.owner"
if [ -e "$STAGE" ]; then
  if [ ! -d "$STAGE" ]; then
    echo "REFUSING: staging path exists and is not a directory: $STAGE" >&2
    exit 1
  fi
  if [ -f "$STAGE_MARKER" ]; then
    : # owned by a previous build-jarchi run
  elif [ -z "$(ls -A "$STAGE" 2>/dev/null)" ]; then
    : # empty; safe to use
  else
    echo "REFUSING: staging directory $STAGE is non-empty and not owned by build-jarchi (missing $STAGE_MARKER); refusing to delete user data." >&2
    exit 1
  fi
else
  mkdir -p "$STAGE" || { echo "ERROR: cannot create staging directory $STAGE" >&2; exit 1; }
fi
printf 'build-jarchi.sh\n' > "$STAGE_MARKER" || exit 1
# Remove only build outputs and our build subdir; never the staging directory itself.
rm -rf "$STAGE/build"
rm -f "$STAGE/com.archimatetool.script.jar" "$STAGE/com.archimatetool.script.commandline.jar"
mkdir -p "$STAGE/build"
MAIN_LIBS=$(ls "$MAIN_LIB"/*.jar | tr '\n' ':')
MAIN_CP="${PLATFORM}${MAIN_LIBS}"
COMMONS_CLI="$SCRIPT_DIR/deps/commons-cli-1.5.0.jar"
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