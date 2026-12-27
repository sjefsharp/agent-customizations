#!/usr/bin/env bash
# Shared preflight for verification entry points. Source this file, then call
# archi_verify_prepare before any suite creates fixtures, logs, or caches.

archi_verify_prepare() {
  local root path canonical owner props effective java marker expected archi archi_real base_props active_home
  for tool in realpath stat id mkdir env sed tail; do
    command -v "$tool" >/dev/null 2>&1 || {
      echo "ISOLATION BLOCKED: required command not found before writes: $tool" >&2; return 2; }
  done
  if [ -z "${ARCHI_VERIFY_ROOT:-}" ] || [ -z "${ARCHI_VERIFY_TOKEN:-}" ]; then
    echo "ISOLATION BLOCKED: run this suite through verify-all.sh with its fresh-root token" >&2
    return 2
  fi
  case "$ARCHI_VERIFY_ROOT" in
    /*) : ;;
    *) echo "ISOLATION BLOCKED: ARCHI_VERIFY_ROOT must be an absolute path" >&2; return 2;;
  esac
  root="$(realpath -e -- "$ARCHI_VERIFY_ROOT" 2>/dev/null)" || {
    echo "ISOLATION BLOCKED: verification root does not exist" >&2; return 2; }
  if [ "$root" != "$ARCHI_VERIFY_ROOT" ] || [ ! -d "$root" ]; then
    echo "ISOLATION BLOCKED: verification root is not a canonical directory" >&2; return 2
  fi
  owner="$(stat -c '%u:%a' -- "$root")" || return 2
  if [ "$owner" != "$(id -u):700" ]; then
    echo "ISOLATION BLOCKED: verification root must be owned by this user with mode 700 (got $owner)" >&2
    return 2
  fi
  marker="$root/.archi-verify.owner"
  [ -f "$marker" ] && [ ! -L "$marker" ] || {
    echo "ISOLATION BLOCKED: private-root ownership marker is missing or unsafe" >&2; return 2; }
  owner="$(stat -c '%u:%a' -- "$marker")" || return 2
  [ "$owner" = "$(id -u):600" ] || {
    echo "ISOLATION BLOCKED: private-root marker has unsafe ownership or mode: $owner" >&2; return 2; }
  expected="$(<"$marker")"
  [ "$expected" = "$ARCHI_VERIFY_TOKEN" ] || {
    echo "ISOLATION BLOCKED: private-root ownership token does not match" >&2; return 2; }

  # Validate the executable/JRE and active profile before creating even private
  # children. A malformed ARCHI override must not leave a partial invocation.
  archi="${ARCHI:-/opt/archi/Archi}"
  [ -x "$archi" ] || { echo "ISOLATION BLOCKED: Archi executable unavailable: $archi" >&2; return 2; }
  archi_real="$(realpath -e -- "$archi" 2>/dev/null)" || {
    echo "ISOLATION BLOCKED: cannot canonicalize Archi executable: $archi" >&2; return 2; }
  [ "$archi_real" = "$archi" ] || {
    echo "ISOLATION BLOCKED: Archi executable path is not canonical: $archi" >&2; return 2; }
  java="$(dirname "$archi_real")/jre/bin/java"
  [ -x "$java" ] || { echo "ISOLATION BLOCKED: bundled Java runtime unavailable: $java" >&2; return 2; }
  base_props="$(env -u JAVA_TOOL_OPTIONS -u _JAVA_OPTIONS -u JDK_JAVA_OPTIONS "$java" -XshowSettings:properties -version 2>&1)" || {
    echo "ISOLATION BLOCKED: bundled JVM identity probe failed before writes" >&2; return 2; }
  active_home="$(printf '%s\n' "$base_props" | sed -n 's/^[[:space:]]*user.home = //p' | tail -n 1)"
  [ -n "$active_home" ] && [ "$(realpath -e -- "$active_home" 2>/dev/null)" = "$active_home" ] || {
    echo "ISOLATION BLOCKED: active Java user.home is missing or noncanonical: $active_home" >&2; return 2; }
  for path in "$active_home/.archi" "$active_home/.archi/dropins"; do
    [ ! -L "$path" ] && [ "$(realpath -m -- "$path" 2>/dev/null)" = "$path" ] || {
      echo "ISOLATION BLOCKED: unsafe active Archi profile path: $path" >&2; return 2; }
  done

  # Validate every existing path before creating any child. Missing paths are
  # allowed only when their normalized lexical path stays directly under root.
  for path in home tmp config cache data state lock results; do
    canonical="$root/$path"
    [ ! -L "$canonical" ] || { echo "ISOLATION BLOCKED: symlinked private path: $canonical" >&2; return 2; }
    [ "$(realpath -m -- "$canonical" 2>/dev/null)" = "$canonical" ] || {
      echo "ISOLATION BLOCKED: private path contains an alias: $canonical" >&2; return 2; }
    if [ -e "$canonical" ]; then
      [ -d "$canonical" ] || { echo "ISOLATION BLOCKED: private path is not a directory: $canonical" >&2; return 2; }
      owner="$(stat -c '%u:%a' -- "$canonical")" || return 2
      [ "$owner" = "$(id -u):700" ] || {
        echo "ISOLATION BLOCKED: private path must be owned by this user with mode 700: $canonical ($owner)" >&2
        return 2; }
    fi
  done
  for path in home tmp config cache data state lock results; do
    canonical="$root/$path"
    [ -d "$canonical" ] || mkdir -m 700 -- "$canonical" || {
      echo "ISOLATION BLOCKED: cannot create $canonical" >&2; return 2; }
  done

  HOME="$root/home"
  TMPDIR="$root/tmp"
  XDG_CONFIG_HOME="$root/config"
  XDG_CACHE_HOME="$root/cache"
  XDG_DATA_HOME="$root/data"
  XDG_STATE_HOME="$root/state"
  unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS JDK_JAVA_OPTIONS
  JAVA_TOOL_OPTIONS="-Duser.home=$HOME"
  export HOME TMPDIR XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME JAVA_TOOL_OPTIONS

  # Validate all Archi-specific paths before making any of them.
  for path in "$HOME/.archi" "$HOME/.archi/dropins" "$HOME/Documents" "$HOME/Documents/Archi" "$HOME/Documents/Archi/scripts"; do
    [ ! -L "$path" ] || { echo "ISOLATION BLOCKED: symlink in isolated Archi home: $path" >&2; return 2; }
    [ "$(realpath -m -- "$path" 2>/dev/null)" = "$path" ] || {
      echo "ISOLATION BLOCKED: aliased path in isolated Archi home: $path" >&2; return 2; }
    if [ -e "$path" ]; then
      [ -d "$path" ] || { echo "ISOLATION BLOCKED: expected directory, found non-directory: $path" >&2; return 2; }
      owner="$(stat -c '%u:%a' -- "$path")" || return 2
      [ "$owner" = "$(id -u):700" ] || {
        echo "ISOLATION BLOCKED: private Archi path must be owned by this user with mode 700: $path ($owner)" >&2; return 2; }
    fi
  done
  for path in "$HOME/.archi" "$HOME/.archi/dropins" "$HOME/Documents" "$HOME/Documents/Archi" "$HOME/Documents/Archi/scripts"; do
    [ -d "$path" ] || mkdir -m 700 -- "$path" || {
      echo "ISOLATION BLOCKED: cannot create $path" >&2; return 2; }
  done

  java="$(dirname "$(realpath -e -- "${ARCHI:-/opt/archi/Archi}" 2>/dev/null)")/jre/bin/java"
  [ -x "$java" ] || { echo "ISOLATION BLOCKED: bundled Java runtime unavailable: $java" >&2; return 2; }
  props="$("$java" -XshowSettings:properties -version 2>&1)" || {
    echo "ISOLATION BLOCKED: effective Java user.home probe failed" >&2; return 2; }
  effective="$(printf '%s\n' "$props" | sed -n 's/^[[:space:]]*user.home = //p' | tail -n 1)"
  [ "$effective" = "$HOME" ] || {
    echo "ISOLATION BLOCKED: JVM effective user.home=$effective expected $HOME" >&2; return 2; }
  printf '[isolation] verified effective Java user.home=%s\n' "$effective"
  return 0
}
