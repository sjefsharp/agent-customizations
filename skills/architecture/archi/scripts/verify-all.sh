#!/usr/bin/env bash
#
# verify-all.sh — complete verification: the official native Archi CLI suite
# (verify-archi-cli.sh, T01–T34) PLUS the jArchi functional suite
# (verify-jarchi-cli.sh, T01–T11) PLUS the native view/inspection production
# regression (verify_inspect_models.py, 14 checks).
#
# Contracts (reported explicitly; never collapsed into a bare PASS):
#   FULL COVERAGE      all mandatory checks pass. One clean run is sufficient
#                      to establish full coverage (AC-06).
#   REPRODUCIBILITY    two clean equivalent runs with identical status
#                      sequences. Requires RUNS>=2; a single run is
#                      "NOT ESTABLISHED", not a pass.
#
# Execution isolation: every artifact is under a private per-invocation root
# (BASE, default mktemp -d 0700). Archi/jArchi run with
# JAVA_TOOL_OPTIONS=-Duser.home=<BASE>/home so the real ~/.archi/dropins is
# not used or written. Logs/results are never shared /tmp names.
#
# Exit: 0 iff FULL COVERAGE and (RUNS==1 or REPRODUCIBILITY); 1 otherwise.
# This script reports TECHNICAL results only; it does not grant architectural
# acceptance, independent review, human approval or merge eligibility.
#
set -u

# Pinned test identities are part of the aggregate contract. Counts alone do
# not prove full coverage: a repeated, renamed, or substituted PASS is rejected.
EXPECTED_NATIVE_NAMES=(
  "executable identity"
  "installed version"
  "help output (headless)"
  "create empty model + save (headless xvfb-run)"
  "create empty model from template (headless)"
  "load fixture + save preserves content (headless)"
  "load missing file"
  "load invalid file"
  "bogus option ignored"
  "T10a invalid load: no save + exception reported"
  "T10b abort-on-exception: downstream-provider suppression"
  "CSV export (headless, deterministic)"
  "CSV export options (headless)"
  "XML export (schema-validated)"
  "XML export lang/folders"
  "XML import round trip (fixture)"
  "import Archi model (fixture)"
  "import model update"
  "CSV import reconciles"
  "CSV import into empty model creates nothing"
  "HTML report (headless)"
  "HTML report empty model"
  "Jasper PDF report"
  "Jasper HTML report + locale"
  "save no current model"
  "repeated saveModel first wins"
  "provider priority ordering (headless)"
  "headless xvfb-run explicit (DISPLAY unset)"
  "headless full pipeline (xvfb-run)"
  "OOXML round-trip fidelity (content preserved, folders regrouped)"
  "XML import creates new content"
  "schema-valid but semantically-invalid XML imports"
  "dangling reference rejected by XSD"
  "deterministic failure detection (exit 0 + output/artifacts)"
)
EXPECTED_JARCHI_HEADERS=(
  "-- T01 script.runScript provider registration (bounded, locked --help) --"
  "-- T02 headless execution through Xvfb (DISPLAY unset) --"
  "-- T03 CRUD create + canonical IDs + directionality + in/out navigation --"
  "-- T04 deletion + cascading effects (delete() 0-arg cascades to relationships) --"
  "-- T05 documentation and property management --"
  "-- T06 save / reload / persistence integrity --"
  "-- T07 folder identity and organization preservation --"
  "-- T08 view creation + modification + connection (view.add(rel,srcObj,tgtObj)) --"
  "-- T09 deterministic failure detection (invalid relationship direction) --"
  "-- T10 protection against unintended model mutations (read-only script) --"
  "-- T11 idempotent operations (property set to constant twice) --"
)
EXPECTED_INSPECT_NAMES=(
  "populated view with nested sourceConnection passes --check"
  "inspector reports the nested connection (1) and 2 objects"
  "view-before-element document order passes without false dangling"
  "dangling view relationship is detected (exit 1)"
  "reversed connection direction is detected (exit 1)"
  "missing diagram bounds are detected (exit 1)"
  "dangling view element reference is detected (exit 1)"
  "duplicate diagram object id is reported as its own issue (exit 1)"
  "object with no archimateElement is reported as unattached (exit 1)"
  "malformed XML produces a clean one-line error (exit 2, no traceback)"
  "nested diagram object is included with parent containment (3 objects, parent=o1)"
  "nested valid view passes --check"
  "nested object with dangling element reference is detected (exit 1)"
  "connection involving a nested object is direction-checked (exit 1)"
)
EXPECT_NATIVE=${#EXPECTED_NATIVE_NAMES[@]}
EXPECT_JARCHI=${#EXPECTED_JARCHI_HEADERS[@]}
EXPECT_INSPECT=${#EXPECTED_INSPECT_NAMES[@]}

count_pass() { [ -f "$1" ] || { echo 0; return; }; grep -c '\[PASS\]' "$1" 2>/dev/null || true; }
count_fail() { [ -f "$1" ] || { echo 0; return; }; grep -c '\[FAIL\]' "$1" 2>/dev/null || true; }

validate_status_log() {
  local log="$1" expected="$2" label="$3" pass bad
  [ -f "$log" ] || { echo "[$label] missing output log: $log" >&2; return 1; }
  bad=$(grep -Ec '^[[:space:]]*\[(FAIL|SKIP|UNVERIFIED|BLOCKED)\]' "$log" 2>/dev/null || true)
  if [ "${bad:-0}" -ne 0 ]; then
    echo "[$label] non-PASS mandatory status present ($bad FAIL/SKIP/UNVERIFIED/BLOCKED entries)" >&2
    return 1
  fi
  pass=$(count_pass "$log")
  [ "$pass" -eq "$expected" ] || {
    echo "[$label] expected exactly $expected [PASS] statuses, found $pass" >&2; return 1; }
}

validate_named_passes() {
  local log="$1" expected_name name i=0
  local -a actual=()
  mapfile -t actual < <(grep -E '^[[:space:]]*\[PASS\] ' "$log" 2>/dev/null | sed -E 's/^[[:space:]]*\[PASS\] //')
  [ "${#actual[@]}" -eq "${#EXPECTED_INSPECT_NAMES[@]}" ] || return 1
  for expected_name in "${EXPECTED_INSPECT_NAMES[@]}"; do
    name="${actual[$i]}"
    [ "$name" = "$expected_name" ] || {
      echo "[inspect] identity mismatch at check $((i + 1)): expected '$expected_name', got '$name'" >&2; return 1; }
    i=$((i + 1))
  done
}

validate_jarchi_identities() {
  python3 - "$1" "${EXPECTED_JARCHI_HEADERS[@]}" <<'PY'
import re, sys
path, expected = sys.argv[1], sys.argv[2:]
header = re.compile(r'^-- T[0-9][0-9] .* --$')
status = re.compile(r'^\s*\[(PASS|FAIL|SKIP|UNVERIFIED|BLOCKED)\]')
sections = []
active = None
states = []
with open(path, encoding="utf-8") as fh:
    for line in fh:
        text = line.rstrip("\n")
        if header.match(text):
            if active is not None:
                sections.append((active, states))
            elif states:
                print("[jArchi] status appears before the first named test heading", file=sys.stderr)
                raise SystemExit(1)
            active, states = text, []
            continue
        match = status.match(text)
        if match:
            if active is None:
                print(f"[jArchi] unassociated [{match.group(1)}] status before any test heading", file=sys.stderr)
                raise SystemExit(1)
            states.append(match.group(1))
if active is not None:
    sections.append((active, states))
actual = [name for name, _ in sections]
if actual != expected:
    mismatch = next((i for i, pair in enumerate(zip(actual, expected), 1) if pair[0] != pair[1]), min(len(actual), len(expected)) + 1)
    got = actual[mismatch - 1] if mismatch <= len(actual) else "<missing>"
    want = expected[mismatch - 1] if mismatch <= len(expected) else "<no additional test expected>"
    print(f"[jArchi] identity mismatch at check {mismatch}: expected {want!r}, got {got!r}", file=sys.stderr)
    raise SystemExit(1)
if len(sections) != len(expected):
    print(f"[jArchi] expected {len(expected)} named tests, found {len(sections)}", file=sys.stderr)
    raise SystemExit(1)
for i, (name, statuses) in enumerate(sections, 1):
    if statuses != ["PASS"]:
        print(f"[jArchi] check {i} must have exactly one associated [PASS] and no other status; got {statuses}", file=sys.stderr)
        raise SystemExit(1)
PY
}

validate_native_json() {
  python3 - "$1" "${EXPECTED_NATIVE_NAMES[@]}" <<'PY'
import collections, glob, hashlib, json, os, sys
root, expected_names = sys.argv[1], sys.argv[2:]
try:
    files = sorted(glob.glob(os.path.join(root, "tests", "*.json")))
    with open(os.path.join(root, "summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    records = []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            records.append(json.load(fh))
except (OSError, ValueError) as exc:
    print(f"INVALID native machine results: {exc}", file=sys.stderr)
    raise SystemExit(1)
if not isinstance(summary, dict):
    print("INVALID native summary: expected a JSON object", file=sys.stderr)
    raise SystemExit(1)
records.sort(key=lambda record: record.get("test", -1) if isinstance(record, dict) else -1)
if any(not isinstance(record, dict) or not {"test", "name", "status", "exit_code"}.issubset(record)
       for record in records):
    print("INVALID native result: every record must be a complete JSON object", file=sys.stderr)
    raise SystemExit(1)
ids = [record.get("test") for record in records]
names = [record.get("name") for record in records]
if len(records) != len(expected_names) or ids != list(range(1, len(expected_names) + 1)):
    print(f"INVALID native test identities: count={len(records)} ids={ids}", file=sys.stderr)
    raise SystemExit(1)
if names != expected_names:
    mismatch = next(i for i, (actual, expected) in enumerate(zip(names, expected_names), 1)
                    if actual != expected)
    print(f"INVALID native test identity at {mismatch}: expected={expected_names[mismatch-1]!r} got={names[mismatch-1]!r}", file=sys.stderr)
    raise SystemExit(1)
counts = collections.Counter(record.get("status") for record in records)
if any(status not in {"pass", "fail", "info", "unverified"} for status in counts):
    print(f"INVALID native status value: {dict(counts)}", file=sys.stderr)
    raise SystemExit(1)
expected_overall = "PASS" if counts["fail"] == 0 and counts["unverified"] == 0 else "FAIL"
if (summary.get("tests"), summary.get("passed"), summary.get("failed"),
    summary.get("informational"), summary.get("unverified"), summary.get("overall")) != (
        len(expected_names), counts["pass"], counts["fail"], counts["info"],
        counts["unverified"], expected_overall):
    print(f"INVALID native summary/status consistency: summary={summary}, records={dict(counts)}", file=sys.stderr)
    raise SystemExit(1)
identity = [{k: record[k] for k in ("test", "name", "status", "exit_code")} for record in records]
print(hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest())
PY
}

status_sig() {
  local label log
  while [ "$#" -ge 2 ]; do
    label="$1"; log="$2"; shift 2
    printf '## %s\n' "$label"
    grep -E '^-- T[0-9][0-9]|^[[:space:]]*\[(PASS|FAIL|SKIP|UNVERIFIED|BLOCKED|INFO)\]|^\[CHILD\]' "$log" 2>/dev/null || true
  done
}

reproducibility_message() {
  local full="$1" rep="$2" runs="$3"
  if [ "$rep" -eq 1 ]; then
    printf 'YES (identical status sequences over %s clean runs)' "$runs"
  elif [ "$full" -ne 1 ]; then
    printf 'NOT ESTABLISHED (full-coverage gate failed; no valid status-sequence comparison)'
  elif [ "$runs" -ge 2 ]; then
    printf 'NO (status sequences differ across complete clean runs)'
  else
    printf 'NOT ESTABLISHED (single run; two clean equivalent runs required)'
  fi
}

contract_selftest() {
  local parent canonical root owner name header status helper iso_root iso_token iso_rc suite_script sig_a sig_b native_script
  for tool in realpath mktemp stat id python3 grep sed rm mkdir dirname bash; do
    command -v "$tool" >/dev/null 2>&1 || { echo "SELFTEST BLOCKED: missing command $tool" >&2; exit 2; }
  done
  parent="${BASE:-${TMPDIR:-/tmp}}"
  case "$parent" in /*) : ;; *) echo "SELFTEST BLOCKED: BASE parent must be absolute" >&2; exit 2;; esac
  canonical="$(realpath -e -- "$parent" 2>/dev/null)" || { echo "SELFTEST BLOCKED: BASE parent must exist" >&2; exit 2; }
  [ "$canonical" = "$parent" ] && [ "$canonical" != / ] && [ -d "$canonical" ] && [ -w "$canonical" ] || {
    echo "SELFTEST BLOCKED: BASE parent must be a writable canonical directory" >&2; exit 2; }
  root="$(mktemp -d -- "$canonical/verify-contracts.XXXXXX")" || { echo "SELFTEST BLOCKED: cannot create private test root" >&2; exit 2; }
  root="$(realpath -e -- "$root")" || exit 2
  owner="$(stat -c '%u:%a' -- "$root")" || exit 2
  [ "$owner" = "$(id -u):700" ] || { echo "SELFTEST BLOCKED: test root is not private" >&2; exit 2; }
  SELFTEST_PARENT="$canonical"; SELFTEST_ROOT="$root"
  trap 'case "${SELFTEST_ROOT:-}" in "${SELFTEST_PARENT:-/}/verify-contracts."*) rm -rf -- "$SELFTEST_ROOT";; esac' EXIT
  umask 077
  helper="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/verify-isolation.sh"
  native_script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/verify-archi-cli.sh"
  if ! bash "$native_script" --t10-guard-selftest; then
    echo "SELFTEST FAIL: T10 downstream-output absence contract rejected" >&2; exit 1
  fi
  iso_root="$root/invalid-archi-root"; iso_token="invalid-archi-selftest-token"
  mkdir -m 700 -- "$iso_root" || { echo "SELFTEST FAIL: cannot create isolation fixture root" >&2; exit 1; }
  printf '%s' "$iso_token" > "$iso_root/.archi-verify.owner"
  iso_rc=0
  ARCHI=/missing/Archi ARCHI_VERIFY_ROOT="$iso_root" ARCHI_VERIFY_TOKEN="$iso_token" \
    bash -c 'source "$1"; archi_verify_prepare' _ "$helper" >/dev/null 2>&1 || iso_rc=$?
  if [ "$iso_rc" -ne 2 ] || [ ! -f "$iso_root/.archi-verify.owner" ] || [ -e "$iso_root/home" ] || [ -e "$iso_root/tmp" ]; then
    echo "SELFTEST FAIL: invalid ARCHI input was not rejected before isolation writes (exit=$iso_rc)" >&2; exit 1
  fi
  mkdir -m 700 -- "$root/native" || { echo "SELFTEST FAIL: cannot create native fixture root" >&2; exit 1; }
  mkdir -m 700 -- "$root/native/tests" || { echo "SELFTEST FAIL: cannot create native test directory" >&2; exit 1; }
  python3 - "$root/native" "${EXPECTED_NATIVE_NAMES[@]}" <<'PY'
import json, os, sys
root, names = sys.argv[1], sys.argv[2:]
records = [{"test": i, "name": name, "status": "pass", "exit_code": 0} for i, name in enumerate(names, 1)]
for record in records:
    with open(os.path.join(root, "tests", f"{record['test']:02d}.json"), "w", encoding="utf-8") as fh:
        json.dump(record, fh)
summary = {"tests": len(records), "passed": len(records), "failed": 0,
           "informational": 0, "unverified": 0, "overall": "PASS"}
with open(os.path.join(root, "summary.json"), "w", encoding="utf-8") as fh:
    json.dump(summary, fh)
PY
  validate_native_json "$root/native" >/dev/null || { echo "SELFTEST FAIL: expected native identity set rejected" >&2; exit 1; }
  python3 - "$root/native" <<'PY'
import glob, json, os, sys
root=sys.argv[1]
path=sorted(glob.glob(os.path.join(root,"tests","*.json")))[0]
with open(path, encoding="utf-8") as fh: record=json.load(fh)
record["name"]="substituted native identity"
with open(path,"w",encoding="utf-8") as fh: json.dump(record,fh)
PY
  if validate_native_json "$root/native" >/dev/null 2>&1; then
    echo "SELFTEST FAIL: substituted native identity was accepted" >&2; exit 1
  fi
  : > "$root/native.log"
  for name in "${EXPECTED_NATIVE_NAMES[@]}"; do printf '  [PASS] %s\n' "$name" >> "$root/native.log"; done
  validate_status_log "$root/native.log" "$EXPECT_NATIVE" native || { echo "SELFTEST FAIL: all-PASS native status log rejected" >&2; exit 1; }
  for status in SKIP UNVERIFIED BLOCKED FAIL; do
    printf '  [%s] injected non-pass status\n' "$status" >> "$root/native.log"
    if validate_status_log "$root/native.log" "$EXPECT_NATIVE" native >/dev/null 2>&1; then
      echo "SELFTEST FAIL: native [$status] was accepted" >&2; exit 1
    fi
    sed -i '$d' "$root/native.log"
  done

  : > "$root/jarchi.log"
  for header in "${EXPECTED_JARCHI_HEADERS[@]}"; do printf '%s\n  [PASS] test completed\n' "$header" >> "$root/jarchi.log"; done
  validate_jarchi_identities "$root/jarchi.log" || { echo "SELFTEST FAIL: expected jArchi identity set rejected" >&2; exit 1; }
  validate_status_log "$root/jarchi.log" "$EXPECT_JARCHI" jarchi || { echo "SELFTEST FAIL: all-PASS jArchi status log rejected" >&2; exit 1; }
  suite_script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/verify-jarchi-cli.sh"
  grep -Fq 'effective Java user.home matches isolated HOME' "$suite_script" \
    || { echo "SELFTEST FAIL: jArchi status message embeds a per-run HOME" >&2; exit 1; }
  printf 'JAVA_USER_HOME=/tmp/profile-a\n  [PASS] effective Java user.home matches isolated HOME\n' > "$root/sig-a.log"
  printf 'JAVA_USER_HOME=/tmp/profile-b\n  [PASS] effective Java user.home matches isolated HOME\n' > "$root/sig-b.log"
  sig_a="$(status_sig jarchi "$root/sig-a.log")"
  sig_b="$(status_sig jarchi "$root/sig-b.log")"
  [ "$sig_a" = "$sig_b" ] || { echo "SELFTEST FAIL: isolated HOME path changes status signature" >&2; exit 1; }
  python3 - "$root/jarchi-association.log" "$root/jarchi.log" <<'PY'
import sys
out_path, in_path = sys.argv[1:]
with open(in_path, encoding="utf-8") as fh:
    lines = fh.readlines()
out = []
inside_target = False
removed = False
for line in lines:
    if line.startswith("-- T05 "):
        inside_target = True
    elif inside_target and line.startswith("  [PASS] "):
        inside_target = False
        removed = True
        continue
    out.append(line)
if not removed:
    raise SystemExit("could not create missing-associated-pass fixture")
out.insert(0, "  [PASS] unassociated extra result\n")
with open(out_path, "w", encoding="utf-8") as fh:
    fh.writelines(out)
PY
  validate_status_log "$root/jarchi-association.log" "$EXPECT_JARCHI" jarchi \
    || { echo "SELFTEST FAIL: same-count jArchi association fixture was not constructed" >&2; exit 1; }
  if validate_jarchi_identities "$root/jarchi-association.log" >/dev/null 2>&1; then
    echo "SELFTEST FAIL: an unassociated PASS concealed a missing jArchi test result" >&2; exit 1
  fi
  sed -i 's/^-- T11 idempotent/-- T11 substituted/' "$root/jarchi.log"
  if validate_jarchi_identities "$root/jarchi.log" >/dev/null 2>&1; then
    echo "SELFTEST FAIL: substituted jArchi identity was accepted" >&2; exit 1
  fi
  printf '  [UNVERIFIED] injected status\n' >> "$root/jarchi.log"
  if validate_status_log "$root/jarchi.log" "$EXPECT_JARCHI" jarchi >/dev/null 2>&1; then
    echo "SELFTEST FAIL: jArchi [UNVERIFIED] was accepted" >&2; exit 1
  fi

  : > "$root/inspect.log"
  for name in "${EXPECTED_INSPECT_NAMES[@]}"; do printf '  [PASS] %s\n' "$name" >> "$root/inspect.log"; done
  validate_named_passes "$root/inspect.log" || { echo "SELFTEST FAIL: expected inspection identity set rejected" >&2; exit 1; }
  validate_status_log "$root/inspect.log" "$EXPECT_INSPECT" inspect || { echo "SELFTEST FAIL: all-PASS inspection status log rejected" >&2; exit 1; }
  sed -i 's/view-before-element document order passes/renamed view-order check/' "$root/inspect.log"
  if validate_named_passes "$root/inspect.log" >/dev/null 2>&1; then
    echo "SELFTEST FAIL: substituted inspection identity was accepted" >&2; exit 1
  fi
  printf '  [SKIP] injected status\n' >> "$root/inspect.log"
  if validate_status_log "$root/inspect.log" "$EXPECT_INSPECT" inspect >/dev/null 2>&1; then
    echo "SELFTEST FAIL: inspection [SKIP] was accepted" >&2; exit 1
  fi
  if [ "$(reproducibility_message 0 0 2)" != "NOT ESTABLISHED (full-coverage gate failed; no valid status-sequence comparison)" ]; then
    echo "SELFTEST FAIL: failed coverage was misreported as a reproducibility mismatch" >&2; exit 1
  fi
  if [ "$(reproducibility_message 1 0 2)" != "NO (status sequences differ across complete clean runs)" ]; then
    echo "SELFTEST FAIL: differing complete runs were not reported as a reproducibility failure" >&2; exit 1
  fi
  # Exercise the actual installer's pre-existing-pair branch with CRC-valid
  # synthetic bundles. An unusable classpath must be refused without replacing
  # either caller-owned file; the builder-shaped pair must then be accepted.
  local install_script installer_home installer_tmp dropins bad_before bad_after
  install_script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/install-jarchi.sh"
  installer_home="$root/installer-home"; installer_tmp="$root/installer-tmp"
  dropins="$installer_home/.archi/dropins"
  mkdir -m 700 -- "$installer_home" "$installer_tmp" \
    && mkdir -m 700 -- "$installer_home/.archi" \
    && mkdir -m 700 -- "$dropins" \
    || { echo "SELFTEST FAIL: cannot create installer fixture" >&2; exit 1; }
  python3 - "$dropins" <<'PY'
import io, os, sys, zipfile
root=sys.argv[1]
def bundle(path, symbolic_name, classpath, nested=None):
    manifest=("Manifest-Version: 1.0\r\n"
              f"Bundle-SymbolicName: {symbolic_name}\r\n"
              "Bundle-Version: 1.12.0.20261227\r\n"
              f"Bundle-ClassPath: {classpath}\r\n\r\n")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as jar:
        jar.writestr("META-INF/MANIFEST.MF", manifest)
        jar.writestr("plugin.xml", "<plugin/>\\n")
        if nested is not None:
            data=io.BytesIO()
            with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as embedded:
                embedded.writestr("fixture.txt", "valid nested jar\\n")
            jar.writestr(nested, data.getvalue())

def pair(command_classpath):
    bundle(os.path.join(root,"com.archimatetool.script.jar"),
           "com.archimatetool.script", "com.archimatetool.script.jar",
           "com.archimatetool.script.jar")
    bundle(os.path.join(root,"com.archimatetool.script.commandline.jar"),
           "com.archimatetool.script.commandline", command_classpath)
    if command_classpath == ".,commons-cli.jar":
        with zipfile.ZipFile(os.path.join(root,"com.archimatetool.script.commandline.jar"),"a",zipfile.ZIP_DEFLATED) as jar:
            jar.writestr("commons-cli.jar", b"fixture dependency bytes")

pair(".")
PY
  bad_before="$(sha256sum -- "$dropins/com.archimatetool.script.jar" "$dropins/com.archimatetool.script.commandline.jar")|$(stat -c '%d:%i:%a:%u:%g:%s:%Y:%Z' -- "$dropins/com.archimatetool.script.jar" "$dropins/com.archimatetool.script.commandline.jar")"
  local install_rc=0
  HOME="$installer_home" TMPDIR="$installer_tmp" ARCHI=/opt/archi/Archi \
    bash "$install_script" >"$root/installer-invalid.log" 2>&1 || install_rc=$?
  bad_after="$(sha256sum -- "$dropins/com.archimatetool.script.jar" "$dropins/com.archimatetool.script.commandline.jar")|$(stat -c '%d:%i:%a:%u:%g:%s:%Y:%Z' -- "$dropins/com.archimatetool.script.jar" "$dropins/com.archimatetool.script.commandline.jar")"
  if [ "$install_rc" -ne 2 ] || [ "$bad_before" != "$bad_after" ] \
     || ! grep -Fq "command-line Bundle-ClassPath" "$root/installer-invalid.log"; then
    echo "SELFTEST FAIL: unusable pre-existing jArchi pair was not safely rejected (exit=$install_rc)" >&2; exit 1
  fi
  python3 - "$dropins" <<'PY'
import io, os, sys, zipfile
root=sys.argv[1]
# Rebuild the correct main bundle, including the nested classes jar.
main=os.path.join(root,"com.archimatetool.script.jar")
embedded=io.BytesIO()
with zipfile.ZipFile(embedded,"w",zipfile.ZIP_DEFLATED) as jar: jar.writestr("fixture.txt",b"class jar")
with zipfile.ZipFile(main,"w",zipfile.ZIP_DEFLATED) as jar:
    jar.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nBundle-SymbolicName: com.archimatetool.script\r\nBundle-Version: 1.12.0.20261227\r\nBundle-ClassPath: com.archimatetool.script.jar\r\n\r\n")
    jar.writestr("plugin.xml","<plugin/>\\n")
    jar.writestr("com.archimatetool.script.jar",embedded.getvalue())
# The command-line bundle has the exact builder classpath and an embedded
# dependency member; it is only parsed, never loaded as bytecode by this test.
with zipfile.ZipFile(os.path.join(root,"com.archimatetool.script.commandline.jar"),"w",zipfile.ZIP_DEFLATED) as jar:
    jar.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nBundle-SymbolicName: com.archimatetool.script.commandline\r\nBundle-Version: 1.12.0.20261227\r\nBundle-ClassPath: .,commons-cli.jar\r\n\r\n")
    jar.writestr("plugin.xml","<plugin/>\\n")
    jar.writestr("commons-cli.jar",b"fixture dependency bytes")
PY
  install_rc=0
  HOME="$installer_home" TMPDIR="$installer_tmp" ARCHI=/opt/archi/Archi \
    bash "$install_script" >"$root/installer-valid.log" 2>&1 || install_rc=$?
  if [ "$install_rc" -ne 0 ] || ! grep -Fq "leaving the existing installation unchanged" "$root/installer-valid.log"; then
    echo "SELFTEST FAIL: builder-shaped pre-existing jArchi pair was rejected (exit=$install_rc)" >&2; exit 1
  fi
  echo "CONTRACT SELFTEST: PASS — invalid ARCHI rejected before writes; 34 native, 11 jArchi, 14 inspection identities; unassociated jArchi PASS, unstable HOME signature, injected non-PASS, substitutions, failed-run reproducibility wording, and installer classpath/preservation contracts rejected/verified"
}

usage() {
  cat <<'EOF'
Usage: verify-all.sh [--help|--contracts-selftest]
  RUNS=<n>   number of clean runs (default 2; canonical positive integer 1..99)
  BASE=<dir> existing canonical parent directory; a fresh private child is created
Env: NATIVE_SUITE, JARCHI_SUITE, INSPECT_SUITE (test hooks; production defaults unchanged)
EOF
}
case "${1:-}" in
  -h|--help) usage; exit 0;;
  --contracts-selftest) [ "$#" -eq 1 ] || { usage >&2; exit 2; }; contract_selftest; exit $?;;
  "") : ;;
  *) usage >&2; echo "ERROR: unexpected argument: $1" >&2; exit 2;;
esac
[ "$#" -le 1 ] || { usage >&2; exit 2; }

# Validate every caller-controlled input before creating anything. BASE is a
# parent location only; it is never chmodded, used as HOME, or used for logs.
RUNS="${RUNS:-2}"
case "$RUNS" in
  [1-9]|[1-9][0-9]) : ;;
  *) echo "ERROR: RUNS must be a canonical positive integer from 1 to 99 (got '$RUNS')" >&2; exit 2;;
esac
BASE_INPUT="${BASE:-${TMPDIR:-/tmp}}"
case "$BASE_INPUT" in
  /*) : ;;
  *) echo "ERROR: BASE parent must be an absolute canonical path (got '$BASE_INPUT')" >&2; exit 2;;
esac
BASE_CANON="$(realpath -e -- "$BASE_INPUT" 2>/dev/null)" || {
  echo "ERROR: BASE parent must already exist: $BASE_INPUT" >&2; exit 2; }
if [ "$BASE_CANON" != "$BASE_INPUT" ] || [ "$BASE_CANON" = / ] || [ ! -d "$BASE_CANON" ] || [ ! -w "$BASE_CANON" ]; then
  echo "ERROR: BASE must be an existing writable canonical directory with no symlink/alias components: $BASE_INPUT" >&2; exit 2
fi
for tool in realpath mktemp python3 git timeout flock sha256sum sort xargs stat id env sed tail install seq cmp grep ls dirname basename mkdir javac jar cp find tr wc; do
  command -v "$tool" >/dev/null 2>&1 || { echo "ERROR: required command not found: $tool" >&2; exit 2; }
done
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SKILL="$(dirname "$SCRIPTS_DIR")"
if [ -n "${NATIVE_SUITE:-}${JARCHI_SUITE:-}${INSPECT_SUITE:-}" ] && [ "${ARCHI_VERIFY_TEST_MODE:-0}" != 1 ]; then
  echo "ERROR: suite overrides are test-only; set ARCHI_VERIFY_TEST_MODE=1 for a controlled regression" >&2; exit 2
fi
BUILD="$SCRIPTS_DIR/build-jarchi.sh"
NATIVE_SUITE="${NATIVE_SUITE:-$SCRIPTS_DIR/verify-archi-cli.sh}"
JARCHI_SUITE="${JARCHI_SUITE:-$SCRIPTS_DIR/verify-jarchi-cli.sh}"
INSPECT_SUITE="${INSPECT_SUITE:-$SCRIPTS_DIR/verify_inspect_models.py}"
for path in "$BUILD" "$NATIVE_SUITE" "$JARCHI_SUITE"; do
  [ -f "$path" ] && [ -x "$path" ] \
    && [ "$(realpath -e -- "$path" 2>/dev/null)" = "$path" ] || {
      echo "ERROR: required build/native/jArchi input must be an executable, canonical non-symlink file: $path" >&2; exit 2; }
done
[ -f "$INSPECT_SUITE" ] && [ "$(realpath -e -- "$INSPECT_SUITE" 2>/dev/null)" = "$INSPECT_SUITE" ] || {
  echo "ERROR: model-inspection suite must be a canonical non-symlink file: $INSPECT_SUITE" >&2; exit 2; }
ARCHI="/opt/archi/Archi"
[ -x "$ARCHI" ] || { echo "ERROR: canonical Archi executable is unavailable: $ARCHI" >&2; exit 2; }
ARCHI_REAL="$(realpath -e -- "$ARCHI")" || { echo "ERROR: cannot canonicalize Archi executable" >&2; exit 2; }
JAVA="$(dirname "$ARCHI_REAL")/jre/bin/java"
[ -x "$JAVA" ] || { echo "ERROR: bundled Java runtime is unavailable: $JAVA" >&2; exit 2; }
JAVA_BASE_PROPS="$(env -u JAVA_TOOL_OPTIONS -u _JAVA_OPTIONS -u JDK_JAVA_OPTIONS "$JAVA" -XshowSettings:properties -version 2>&1)" || {
  echo "ERROR: bundled Java runtime identity probe failed" >&2; exit 2; }
REAL_JAVA_HOME="$(printf '%s\n' "$JAVA_BASE_PROPS" | sed -n 's/^[[:space:]]*user.home = //p' | tail -n 1)"
[ -n "$REAL_JAVA_HOME" ] || { echo "ERROR: could not determine the bundled JVM's real user.home" >&2; exit 2; }
[ "$(realpath -e -- "$REAL_JAVA_HOME" 2>/dev/null)" = "$REAL_JAVA_HOME" ] || {
  echo "ERROR: active Java user.home is not canonical; refusing verification: $REAL_JAVA_HOME" >&2; exit 2; }
REAL_DROPINS="$REAL_JAVA_HOME/.archi/dropins"
for path in "$REAL_JAVA_HOME/.archi" "$REAL_DROPINS"; do
  [ ! -L "$path" ] || { echo "ERROR: unsafe symlink in active Archi profile: $path" >&2; exit 2; }
done
[ "$(realpath -m -- "$REAL_DROPINS" 2>/dev/null)" = "$REAL_DROPINS" ] || {
  echo "ERROR: active dropins path is aliased; refusing verification: $REAL_DROPINS" >&2; exit 2; }

# Snapshot the active dropins and caller-owned compatibility paths read-only.
tree_snapshot() {
  python3 - "$1" <<'PY'
import hashlib, json, os, stat, sys
root = sys.argv[1]
if not os.path.lexists(root):
    print("ABSENT")
    raise SystemExit
items = []

def stamp(st):
    return (st.st_dev, st.st_ino, stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def visit(path, rel):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        items.append((rel, "link", stamp(st), os.readlink(path)))
    elif stat.S_ISDIR(st.st_mode):
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NOATIME", 0)
        fd = os.open(path, flags)
        try:
            items.append((rel, "dir", stamp(os.fstat(fd))))
            names = sorted(os.listdir(fd))
        finally:
            os.close(fd)
        for name in names:
            visit(os.path.join(path, name), os.path.join(rel, name))
    elif stat.S_ISREG(st.st_mode):
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NOATIME", 0)
        fd = os.open(path, flags)
        h = hashlib.sha256()
        with os.fdopen(fd, "rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
            final = os.fstat(f.fileno())
        items.append((rel, "file", stamp(final), h.hexdigest()))
    else:
        items.append((rel, "other", stamp(st)))
visit(root, ".")
print(hashlib.sha256(json.dumps(items, separators=(",", ":")).encode()).hexdigest())
PY
}
REAL_DROPINS="$REAL_JAVA_HOME/.archi/dropins"
REAL_BEFORE="$(tree_snapshot "$REAL_DROPINS")" || { echo "ERROR: cannot snapshot active dropins" >&2; exit 2; }
REPO="$BASE_CANON/repo"             # caller-owned, read-only preservation target
REPO_BEFORE="$(tree_snapshot "$REPO")" || { echo "ERROR: cannot snapshot caller checkout" >&2; exit 2; }
PARENT_HOME_BEFORE="$(tree_snapshot "$BASE_CANON/home")"
PARENT_STAGE_BEFORE="$(tree_snapshot "$BASE_CANON/stage")"
PARENT_LOGS_BEFORE="$(tree_snapshot "$BASE_CANON/logs")"

# Make a fresh invocation root; every run artifact is contained beneath it.
umask 077
RUN_ROOT="$(mktemp -d -- "$BASE_CANON/skills-verify.XXXXXX")" || { echo "[SETUP FAIL] cannot create private invocation root under $BASE_CANON" >&2; exit 1; }
RUN_ROOT="$(realpath -e -- "$RUN_ROOT")" || { echo "[SETUP FAIL] cannot canonicalize invocation root" >&2; exit 1; }
case "$RUN_ROOT" in "$BASE_CANON"/skills-verify.*) : ;; *) echo "[SETUP FAIL] invocation root escaped BASE parent: $RUN_ROOT" >&2; exit 1;; esac
ROOT_OWNER="$(stat -c '%u:%a' -- "$RUN_ROOT")" || { echo "[SETUP FAIL] cannot inspect invocation-root ownership" >&2; exit 1; }
[ "$ROOT_OWNER" = "$(id -u):700" ] || { echo "[SETUP FAIL] invocation root is not private and exclusively owned: owner/mode=$ROOT_OWNER" >&2; exit 1; }
init_profile_root() {
  local path="$1" token
  mkdir -m 700 -- "$path" || return 1
  token="$(python3 -c 'import secrets; print(secrets.token_hex(32))')" || return 1
  printf '%s' "$token" > "$path/.archi-verify.owner" || return 1
  [ "$(stat -c '%u:%a' -- "$path/.archi-verify.owner")" = "$(id -u):600" ] || return 1
  ARCHI_VERIFY_TOKEN="$token"
}
mkdir -m 700 -- "$RUN_ROOT/logs" || { echo "[SETUP FAIL] cannot create private logs directory" >&2; exit 1; }
init_profile_root "$RUN_ROOT/bootstrap" || {
  echo "[SETUP FAIL] cannot initialize private bootstrap profile" >&2; exit 1; }
ARCHI_VERIFY_ROOT="$RUN_ROOT/bootstrap"
source "$SCRIPTS_DIR/verify-isolation.sh"
archi_verify_prepare || { echo "[ISOLATION FAIL] bootstrap profile was not isolated" >&2; exit 1; }
STAGE="$RUN_ROOT/stage"            # must be new; build script creates it exclusively
printf '[isolation] invocation root: %s\n' "$RUN_ROOT"
printf '[isolation] bootstrap Java user.home: %s (verified by bundled JVM)\n' "$HOME"

EXPECT_PER_RUN=$((EXPECT_NATIVE + EXPECT_JARCHI + EXPECT_INSPECT))
EXPECT_TOTAL=$((EXPECT_PER_RUN * RUNS))
GOOD_RUNS=0
TOTAL_PASS=0; TOTAL_FAIL=0; OVERALL=0
ISOLATION_OK=1

# On every exit after the private root exists, compare active dropins and known
# caller-owned paths with their before-state snapshots. This includes failed
# provisioning; no historical active-dropins state is restored or inferred.
ISOLATION_OK=1
AUDIT_DONE=0
audit_preservation() {
  local current ok=1 p before after pair
  current="$(tree_snapshot "$REAL_DROPINS")"
  if [ "$current" != "$REAL_BEFORE" ]; then
    echo "[preservation] BLOCKED active dropins changed: before=$REAL_BEFORE after=$current" >&2
    ok=0
  else
    echo "[preservation] active dropins unchanged: sha256=$current"
  fi
  for pair in \
    "$REPO|$REPO_BEFORE" \
    "$BASE_CANON/home|$PARENT_HOME_BEFORE" \
    "$BASE_CANON/stage|$PARENT_STAGE_BEFORE" \
    "$BASE_CANON/logs|$PARENT_LOGS_BEFORE"; do
    p="${pair%%|*}"; before="${pair#*|}"; after="$(tree_snapshot "$p")"
    if [ "$after" != "$before" ]; then
      echo "[preservation] BLOCKED caller path changed: $p before=$before after=$after" >&2
      ok=0
    else
      echo "[preservation] caller path unchanged: $p sha256=$after"
    fi
  done
  ISOLATION_OK=$ok
  [ "$ok" -eq 1 ]
}
_on_exit() {
  local rc=$?
  if [ "$AUDIT_DONE" -eq 0 ]; then audit_preservation || rc=1; AUDIT_DONE=1; fi
  trap - EXIT
  exit "$rc"
}
trap _on_exit EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

# --- build once into fresh staging under this invocation root. ---------------
PIN="9d9fe22f203561a7d24732fd90ea8fb71ee0328b"
if [ -e "$REPO" ]; then
  echo "[source] preserving caller checkout $REPO (read-only; build uses a fresh clone)"
fi
BUILD_ROOT="$(mktemp -d -- "$RUN_ROOT/build.XXXXXX")" || { echo "[SOURCE FAIL] cannot create private build root"; exit 1; }
BUILD_REPO="$BUILD_ROOT/repo"
git clone --quiet https://github.com/archimatetool/archi-scripting-plugin "$BUILD_REPO" || {
  echo "[SOURCE FAIL] could not clone pinned jArchi source"; exit 1; }
git -C "$BUILD_REPO" checkout --detach "$PIN" >/dev/null 2>&1 || {
  echo "[SOURCE FAIL] could not checkout pinned $PIN"; exit 1; }
HEAD=$(git -C "$BUILD_REPO" rev-parse HEAD 2>/dev/null || echo missing)
if [ "$HEAD" != "$PIN" ]; then
  echo "[SOURCE FAIL] HEAD=$HEAD != pinned $PIN"; exit 1
fi
echo "[source] fresh pinned build clone verified @ $HEAD"

if ! bash "$BUILD" "$BUILD_REPO" "$STAGE" >"$RUN_ROOT/logs/jarchi_build.log" 2>&1; then
  echo "[BUILD FAIL] jArchi build failed (see $RUN_ROOT/logs/jarchi_build.log)"; exit 1
fi
for j in com.archimatetool.script.jar com.archimatetool.script.commandline.jar; do
  if [ ! -s "$STAGE/$j" ]; then
    echo "[BUILD FAIL] missing/empty $STAGE/$j"; exit 1
  fi
done
echo "[build] jArchi 1.12.0 bundles built once from pinned source @ $HEAD; each clean run gets an isolated install"

run_suite() {
  local log=$1; shift
  timeout --kill-after=30s 900 "$@" >"$log" 2>&1
  return $?
}

for run in $(seq 1 "$RUNS"); do
  PROFILE_ROOT="$RUN_ROOT/profile_$run"
  init_profile_root "$PROFILE_ROOT" || { echo "[SETUP FAIL] cannot initialize isolated profile for run $run" >&2; exit 1; }
  ARCHI_VERIFY_ROOT="$PROFILE_ROOT"
  archi_verify_prepare || { echo "[ISOLATION FAIL] profile $run was not isolated" >&2; exit 1; }
  PROFILE_HOME="$HOME"
  DROPINS="$PROFILE_HOME/.archi/dropins"
  for j in com.archimatetool.script.jar com.archimatetool.script.commandline.jar; do
    if [ -e "$DROPINS/$j" ] || [ -L "$DROPINS/$j" ]; then
      echo "[INSTALL FAIL] fresh profile $run unexpectedly contains $j; refusing overwrite" >&2; exit 1
    fi
    install -m 0644 -- "$STAGE/$j" "$DROPINS/$j" || { echo "[INSTALL FAIL] could not install $j into fresh profile $run" >&2; exit 1; }
    cmp -s -- "$STAGE/$j" "$DROPINS/$j" || { echo "[INSTALL FAIL] installed bundle differs from built bundle: $j" >&2; exit 1; }
  done
  PRIVATE_STATE_BEFORE="$(tree_snapshot "$PROFILE_HOME/.archi")|$(tree_snapshot "$PROFILE_HOME/Documents/Archi")"
  echo "======================================================================"
  echo " RUN $run/$RUNS — independently isolated profile $PROFILE_ROOT"
  echo " effective Java user.home: $PROFILE_HOME"
  echo "======================================================================"
  RUN_OK=1

  # --- native CLI suite (T01–T34), own results under the profile root ---
  RESULTS_DIR="$PROFILE_ROOT/results/native" ARCHI_VERIFY_ROOT="$PROFILE_ROOT" ARCHI_VERIFY_TOKEN="$ARCHI_VERIFY_TOKEN" \
    run_suite "$RUN_ROOT/logs/native_$run.txt" "$NATIVE_SUITE"; N_EC=$?
  NP=$(count_pass "$RUN_ROOT/logs/native_$run.txt"); NF=$(count_fail "$RUN_ROOT/logs/native_$run.txt")
  N_JSON_SIGNATURE="invalid"
  if N_JSON_SIGNATURE=$(validate_native_json "$PROFILE_ROOT/results/native"); then
    echo "  Native JSON      : $EXPECT_NATIVE unique named test records; identity sha256=$N_JSON_SIGNATURE"
  else
    echo "  Native JSON      : INVALID, missing, inconsistent, or substituted machine-readable results"
    OVERALL=1; RUN_OK=0
  fi
  echo "  Native CLI suite : $NP passed, $NF failed (exit $N_EC)"
  if [ "$N_EC" -ne 0 ]; then
    if [ "$N_EC" -ge 128 ]; then echo "  NATIVE EXIT $N_EC (timeout/signal)"; else echo "  NATIVE EXIT $N_EC (non-zero)"; fi
    OVERALL=1; RUN_OK=0
  fi
  if [ "$NP" -ne "$EXPECT_NATIVE" ]; then echo "  UNEXPECTED native PASS count: $NP (expected $EXPECT_NATIVE)"; OVERALL=1; RUN_OK=0; fi
  if [ "$NF" -ne 0 ]; then echo "  native FAIL count: $NF"; OVERALL=1; RUN_OK=0; fi
  if ! validate_status_log "$RUN_ROOT/logs/native_$run.txt" "$EXPECT_NATIVE" native; then
    OVERALL=1; RUN_OK=0
  fi

  # --- jArchi suite (T01–T11), same isolated effective HOME ---
  ARCHI_VERIFY_ROOT="$PROFILE_ROOT" ARCHI_VERIFY_TOKEN="$ARCHI_VERIFY_TOKEN" ARCHI_LOCK="$PROFILE_ROOT/lock/archi.lock" \
    run_suite "$RUN_ROOT/logs/jarchi_$run.txt" "$JARCHI_SUITE"; J_EC=$?
  JP=$(count_pass "$RUN_ROOT/logs/jarchi_$run.txt"); JF=$(count_fail "$RUN_ROOT/logs/jarchi_$run.txt")
  echo "  jArchi suite     : $JP passed, $JF failed (exit $J_EC)"
  if [ "$J_EC" -ne 0 ]; then
    if [ "$J_EC" -ge 128 ]; then echo "  JARCHI EXIT $J_EC (timeout/signal)"; else echo "  JARCHI EXIT $J_EC (non-zero)"; fi
    OVERALL=1; RUN_OK=0
  fi
  if [ "$JP" -ne "$EXPECT_JARCHI" ]; then echo "  UNEXPECTED jArchi PASS count: $JP (expected $EXPECT_JARCHI)"; OVERALL=1; RUN_OK=0; fi
  if [ "$JF" -ne 0 ]; then echo "  jArchi FAIL count: $JF"; OVERALL=1; RUN_OK=0; fi
  if ! validate_jarchi_identities "$RUN_ROOT/logs/jarchi_$run.txt" \
      || ! validate_status_log "$RUN_ROOT/logs/jarchi_$run.txt" "$EXPECT_JARCHI" jarchi; then
    OVERALL=1; RUN_OK=0
  fi

  # --- native view/content inspection production regression ---
  run_suite "$RUN_ROOT/logs/inspect_$run.txt" python3 "$INSPECT_SUITE"; IE=$?
  IP=$(count_pass "$RUN_ROOT/logs/inspect_$run.txt"); IF=$(count_fail "$RUN_ROOT/logs/inspect_$run.txt")
  echo "  inspect_models   : $IP passed, $IF failed (exit $IE)"
  if [ "$IE" -ne 0 ]; then
    if [ "$IE" -ge 128 ]; then echo "  INSPECT EXIT $IE (timeout/signal)"; else echo "  INSPECT EXIT $IE (non-zero)"; fi
    OVERALL=1; RUN_OK=0
  fi
  if [ "$IP" -ne "$EXPECT_INSPECT" ]; then echo "  UNEXPECTED inspect PASS count: $IP (expected $EXPECT_INSPECT)"; OVERALL=1; RUN_OK=0; fi
  if [ "$IF" -ne 0 ]; then echo "  inspect FAIL count: $IF"; OVERALL=1; RUN_OK=0; fi
  if ! validate_named_passes "$RUN_ROOT/logs/inspect_$run.txt" \
      || ! validate_status_log "$RUN_ROOT/logs/inspect_$run.txt" "$EXPECT_INSPECT" inspect; then
    OVERALL=1; RUN_OK=0
  fi

  PRIVATE_STATE_AFTER="$(tree_snapshot "$PROFILE_HOME/.archi")|$(tree_snapshot "$PROFILE_HOME/Documents/Archi")"
  if [ "$PRIVATE_STATE_AFTER" = "$PRIVATE_STATE_BEFORE" ]; then
    echo "  RUNTIME CACHE: NOT CREATED/OBSERVED in the isolated profile"
    OVERALL=1; RUN_OK=0
  else
    echo "  RUNTIME CACHE: created/updated only in isolated HOME (before=$PRIVATE_STATE_BEFORE after=$PRIVATE_STATE_AFTER)"
  fi

  status_sig native "$RUN_ROOT/logs/native_$run.txt" \
    jarchi "$RUN_ROOT/logs/jarchi_$run.txt" \
    inspect "$RUN_ROOT/logs/inspect_$run.txt" > "$RUN_ROOT/logs/sig_$run.txt"
  printf 'RUNTIME_CACHE_CHANGED=%s\n' "$([ "$PRIVATE_STATE_AFTER" != "$PRIVATE_STATE_BEFORE" ] && echo yes || echo no)" >> "$RUN_ROOT/logs/sig_$run.txt"
  printf 'NATIVE_JSON_IDENTITY=%s\n' "$N_JSON_SIGNATURE" >> "$RUN_ROOT/logs/sig_$run.txt"

  if [ "$RUN_OK" -eq 1 ]; then
    echo "  RUN $run: ALL PASS ($NP+$JP+$IP = $EXPECT_PER_RUN expected)"
    GOOD_RUNS=$((GOOD_RUNS + 1))
  else
    echo "  RUN $run: FAILURES PRESENT"
    grep -E '\[FAIL\]|SUMMARY|RESULTS|UNEXPECTED|EXIT [1-9][0-9]*' \
      "$RUN_ROOT/logs/native_$run.txt" "$RUN_ROOT/logs/jarchi_$run.txt" "$RUN_ROOT/logs/inspect_$run.txt" 2>/dev/null | sed 's/^/    /'
  fi
  TOTAL_PASS=$((TOTAL_PASS + NP + JP + IP)); TOTAL_FAIL=$((TOTAL_FAIL + NF + JF + IF))
done

# --- preservation proof also runs on early provisioning failure via EXIT trap. --
audit_preservation || ISOLATION_OK=0
AUDIT_DONE=1

# --- contract computation ----------------------------------------------------
FULL=0
if [ "$OVERALL" -eq 0 ] && [ "$TOTAL_FAIL" -eq 0 ] && [ "$TOTAL_PASS" -eq "$EXPECT_TOTAL" ] && [ "$GOOD_RUNS" -eq "$RUNS" ]; then
  FULL=1
fi

REP=0
if [ "$FULL" -eq 1 ] && [ "$RUNS" -ge 2 ]; then
  SAME=1
  for r in $(seq 2 "$RUNS"); do
    if ! cmp -s "$RUN_ROOT/logs/sig_1.txt" "$RUN_ROOT/logs/sig_$r.txt"; then SAME=0; fi
  done
  if [ "$SAME" -eq 1 ]; then REP=1; fi
fi

echo "======================================================================"
echo " FINAL: over $RUNS runs — ${TOTAL_PASS} passed, ${TOTAL_FAIL} failed (expected ${EXPECT_TOTAL})"
echo " CONTRACT: FULL COVERAGE: $([ "$FULL" -eq 1 ] && echo YES || echo NO)"
echo " REPRODUCIBILITY: $(reproducibility_message "$FULL" "$REP" "$RUNS")"
echo " ISOLATION: $([ "$ISOLATION_OK" -eq 1 ] && echo OK || echo BLOCKED)"
if [ "$FULL" -eq 1 ] && { [ "$RUNS" -eq 1 ] || [ "$REP" -eq 1 ]; } && [ "$ISOLATION_OK" -eq 1 ]; then
  if [ "$REP" -eq 1 ]; then
    echo " TECHNICAL RESULT: PASS (full coverage and reproducibility)"
  else
    echo " TECHNICAL RESULT: PASS — full coverage only; reproducibility NOT ESTABLISHED"
  fi
  echo " ACCEPTANCE: NOT GRANTED BY AUTOMATION — independent review, human approval and merge eligibility are separate"
  exit 0
else
  echo " TECHNICAL RESULT: FAIL/PARTIAL — full coverage or reproducibility or isolation not established"
  echo " ACCEPTANCE: NOT GRANTED BY AUTOMATION — independent review, human approval and merge eligibility are separate"
  exit 1
fi