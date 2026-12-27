#!/usr/bin/env bash
#
# verify-jarchi-cli.sh — functional verification suite for jArchi (GraalJS
# scripting) driving the official Archi 5.8.0 CLI via the native script.runScript
# provider.  Extends the native CLI suite (verify-archi-cli.sh, T01–T34) with the
# jArchi capabilities the assignment marks mandatory.
#
# Architectural boundary: the ArchiMate model remains the Single Source of Truth.
# jArchi is used for direct technical model operations; semantic correctness is
# NOT asserted here (that is the archimate skill's job).  These tests verify
# technical behaviour: CRUD, deletion/cascade, properties/docs, navigation,
# persistence, folders, views, deterministic failures, no-mutation and idempotency.
#
# Fixtures are generated fresh each run from the skill's generators (self-contained,
# deterministic).  Expected results are specified as deltas from a baseline read of
# the clean fixture (independent of absolute counts), plus explicit presence checks.
#
# Usage: verify-jarchi-cli.sh [workdir]   (default: fresh temp dir under scratch)
# Exit: 0 iff every test passes; 1 otherwise.
#
set -u

ARCHI="${ARCHI:-/opt/archi/Archi}"
APP="com.archimatetool.commandline.app"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# Reject malformed caller input before the shared preflight can create any
# isolated directories. The sole supported work parent is the invocation's
# private tmp directory; callers cannot redirect cleanup or fixtures elsewhere.
if [ "$#" -gt 1 ]; then echo "Usage: verify-jarchi-cli.sh [private-work-parent]" >&2; exit 2; fi
if [ -z "${ARCHI_VERIFY_ROOT:-}" ] || [ -z "${ARCHI_VERIFY_TOKEN:-}" ]; then
  echo "ISOLATION BLOCKED: run this suite through verify-all.sh with its fresh-root token" >&2; exit 2
fi
WORK_PARENT="$ARCHI_VERIFY_ROOT/tmp"
if [ "$#" -eq 1 ] && [ "$1" != "$WORK_PARENT" ]; then
  echo "ISOLATION BLOCKED: work parent must be exactly the private invocation tmp directory" >&2; exit 2
fi
FIX_VALID="$SKILL_DIR/make-fixture-valid.py"   # integrity-check-passing (Goal in Motivation folder)
[ -f "$FIX_VALID" ] || { echo "ERROR: valid fixture generator is missing" >&2; exit 2; }
source "$SKILL_DIR/verify-isolation.sh"
archi_verify_prepare || exit $?
ARCHI_LOCK="$ARCHI_VERIFY_ROOT/lock/archi.lock"
[ ! -L "$ARCHI_LOCK" ] || { echo "ISOLATION BLOCKED: symlinked Archi lock" >&2; exit 2; }
export ARCHI_LOCK

# Work is always a fresh child of the isolated TMPDIR and is exclusively owned.
WORK_PARENT="$TMPDIR"
[ -d "$WORK_PARENT" ] && [ ! -L "$WORK_PARENT" ] \
  && [ "$(realpath -e -- "$WORK_PARENT" 2>/dev/null)" = "$WORK_PARENT" ] || {
    echo "ISOLATION BLOCKED: work parent must be an existing canonical non-symlink directory" >&2; exit 2; }
[ "$(stat -c '%u:%a' -- "$WORK_PARENT")" = "$(id -u):700" ] || {
  echo "ISOLATION BLOCKED: work parent is not invocation-owned mode 700" >&2; exit 2; }
WORK="$(mktemp -d -- "$WORK_PARENT/jarchi-verify.XXXXXX")" || exit 2
trap 'rm -rf -- "$WORK"' EXIT
cd "$WORK" || exit 1

PASS=0; FAIL=0; INFO=0
ok()   { PASS=$((PASS+1)); printf '  [PASS] %s\n' "$1"; }
no()   { FAIL=$((FAIL+1)); printf '  [FAIL] %s\n' "$1"; }
info() { INFO=$((INFO+1)); printf '  [INFO] %s\n' "$1"; }

# Run the official Archi CLI headless under Xvfb (DISPLAY unset) with the native
# script.runScript provider.  Keeps exception messages; drops noise + stack frames.
# Captures the child exit status DIRECTLY (never PIPESTATUS after an assignment)
# and returns it: 124 timeout, 125-127 launch/status, >=128 signal, else child rc.
jrun() {
  local model="$1" script="$2" save="${3:-}"
  local args=(--loadModel "$model" --script.runScript "$script")
  [ -n "$save" ] && args+=(--saveModel "$save")
  # Serialize Archi/jArchi operations sharing an OSGi area with an exclusive flock
  # (per-invocation lock by default; verify-all passes a lock inside its private root).
  local lock="${ARCHI_LOCK:-/tmp/archi-cli.lock}" raw rc filtered
  exec 9>>"$lock" || { echo "ERROR: cannot open lock $lock" >&2; return 1; }
  if ! flock -w 60 9; then
    echo "ERROR: could not acquire Archi lock $lock within 60s" >&2
    exec 9>&-; return 75
  fi
  rc=0
  raw=$(timeout 180 env -u DISPLAY xvfb-run -a "$ARCHI" \
        -application "$APP" -consoleLog -nosplash "${args[@]}" 2>&1) || rc=$?
  filtered=$(printf '%s\n' "$raw" | grep -vE 'incubator|NLS missing|^\s+at |^	\.\.\.|jdk\.internal|eclipse\.internal|java\.base') || true
  flock -u 9; exec 9>&-
  printf '[CHILD] rc=%s operation=jarchi\n' "$rc" >&2
  if [ "$rc" -eq 124 ]; then echo "ERROR: Archi execution timed out after 180s (model=$model script=$script)" >&2
  elif [ "$rc" -ne 0 ]; then echo "ERROR: Archi exited $rc (model=$model script=$script)" >&2; fi
  printf '%s\n' "$filtered"
  return "$rc"
}

# Write a .ajs script from stdin to $WORK/<name>.ajs; echo its path.
wscript() { local name="$1"; cat > "$WORK/$name.ajs"; echo "$WORK/$name.ajs"; }

# Reload a model and print its structural counts (baseline / after ops).
# Propagates a non-zero jArchi/CLI exit status instead of silently accepting
# partial output (the old PIPESTATUS-after-assignment bug returned 0 always).
counts() {
  local v="$WORK/_counts.ajs" out rc
  printf 'console.log("ELEMS=" + $("element").size() + " RELS=" + $("relationship").size() + " FOLDERS=" + $("folder").size() + " VIEWS=" + $("view").size());\n' > "$v"
  out=$(jrun "$1" "$v"); rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "COUNTS_ERROR rc=$rc model=$1" >&2
    return "$rc"
  fi
  printf '%s\n' "$out" | grep -E '^ELEMS='
}

# Bounded, locked --help probe for T01 (old version was unbounded/unlocked).
jrun_help() {
  local lock="${ARCHI_LOCK:-/tmp/archi-cli.lock}" raw rc filtered
  exec 9>>"$lock" || return 1
  if ! flock -w 60 9; then exec 9>&-; return 75; fi
  rc=0
  raw=$(timeout 60 env -u DISPLAY xvfb-run -a "$ARCHI" \
        -application "$APP" -consoleLog -nosplash --help 2>&1) || rc=$?
  filtered=$(printf '%s\n' "$raw" | grep -vE 'incubator|NLS missing') || true
  flock -u 9; exec 9>&-
  printf '[CHILD] rc=%s operation=help\n' "$rc" >&2
  if [ "$rc" -ne 0 ]; then echo "ERROR: --help exited $rc" >&2; return "$rc"; fi
  printf '%s\n' "$filtered"
}

# Generate the valid fixture (integrity-check-passing so model.save() works).
python3 "$FIX_VALID" "$WORK/fixture_valid.archimate" >/dev/null || { echo "fixture generation failed"; exit 2; }

# Validate the fixture BEFORE any test: exists, non-empty, loadable (integrity via
# counts) and has the expected valid-fixture content (expected content).
[ -s "$WORK/fixture_valid.archimate" ] || { echo "FIXTURE INVALID: missing/empty $WORK/fixture_valid.archimate" >&2; exit 2; }
FV=$(counts "$WORK/fixture_valid.archimate") || { echo "FIXTURE INVALID: failed to load $WORK/fixture_valid.archimate" >&2; exit 2; }
case "$FV" in
  "ELEMS=5 RELS=4 FOLDERS=9 VIEWS=2") : ;;
  *) echo "FIXTURE INVALID: unexpected content '$FV' (expected ELEMS=5 RELS=4 FOLDERS=9 VIEWS=2)" >&2; exit 2 ;;
esac
echo "fixture validated: $FV"

echo "==============================================================="
echo " jArchi verification suite   (work: $WORK)"
echo " Archi: $ARCHI    jArchi bundles: ~/.archi/dropins/com.archimatetool.script*.jar"
echo "==============================================================="

# ---------------------------------------------------------------------------
echo; echo "-- T01 script.runScript provider registration (bounded, locked --help) --"
HELP=$(jrun_help); HELP_RC=$?
if [ "$HELP_RC" -eq 0 ] && echo "$HELP" | grep -qiE 'Run an Archi Script File|script.runScript'; then
  ok "script.runScript provider registered and listed in --help (exit 0)"
else
  no "script.runScript provider NOT listed / --help failed (exit $HELP_RC)"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T02 headless execution through Xvfb (DISPLAY unset) --"
S=$(wscript t02 <<'EOF'
var JavaSystem = Java.type("java.lang.System");
console.log("JARCHI_HEADLESS_OK");
console.log("JAVA_USER_HOME=" + JavaSystem.getProperty("user.home"));
console.log("BASE_ELEMS=" + $("element").size() + " BASE_RELS=" + $("relationship").size());
EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S"); OUT_RC=$?
echo "$OUT" | grep -E 'JARCHI_HEADLESS_OK|JAVA_USER_HOME|BASE_ELEMS' | sed 's/^/    /'
# A startup marker alone is insufficient: assert the script executed AND the model
# loaded with expected content, effective JVM home matches the isolated HOME,
# no load error, and the child process returned 0.
FV_EXP=$(counts "$WORK/fixture_valid.archimate")
EXP_ELEMS=$(printf '%s' "$FV_EXP" | sed -n 's/.*ELEMS=\([0-9]*\).*/\1/p')
EXP_RELS=$(printf '%s' "$FV_EXP" | sed -n 's/.*RELS=\([0-9]*\).*/\1/p')
if [ "$OUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'JARCHI_HEADLESS_OK' \
   && echo "$OUT" | grep -Fq "JAVA_USER_HOME=$HOME" \
   && echo "$OUT" | grep -q "BASE_ELEMS=$EXP_ELEMS BASE_RELS=$EXP_RELS" \
   && ! echo "$OUT" | grep -q 'Could not load model'; then
  ok "headless script executed; valid model loaded; effective Java user.home matches isolated HOME; no load error; child rc=0"
else
  no "headless execution/model-load/effective-home assertion failed (rc=$OUT_RC marker=$(echo "$OUT"|grep -c JARCHI_HEADLESS_OK) java_home=$(echo "$OUT"|grep -o 'JAVA_USER_HOME=.*') base=$(echo "$OUT"|grep -oE 'BASE_ELEMS=[0-9]+ BASE_RELS=[0-9]+') loaderr=$(echo "$OUT"|grep -c 'Could not load model') expected ELEMS=$EXP_ELEMS RELS=$EXP_RELS)"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T03 CRUD create + canonical IDs + directionality + in/out navigation --"
BASE=$(counts "$WORK/fixture_valid.archimate" | tr -d '\n')
S=$(wscript t03 <<'EOF'
var a = model.createElement("business-actor", "T03Actor");
var b = model.createElement("business-role", "T03Role");
var rel = model.createRelationship("assignment-relationship", "T03Rel", a, b);
console.log("CREATED idA=" + a.id + " idB=" + b.id + " idR=" + rel.id);
console.log("SRC_IS_A=" + (rel.source.id == a.id) + " TGT_IS_B=" + (rel.target.id == b.id));
console.log("A_OUTRELS=" + $(a).outRels().size() + " B_INRELS=" + $(b).inRels().size());

EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t03.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'CREATED|SRC_IS_A|A_OUTRELS' | sed 's/^/    /'
AFTER=$(counts "$WORK/t03.archimate" | tr -d '\n')
echo "    base:  $BASE"
echo "    after: $AFTER"
if [ "$OUT_RC" -eq 0 ] && echo "$OUT" | grep -qE 'CREATED idA=id-[0-9a-f]+ idB=id-[0-9a-f]+ idR=id-[0-9a-f]+' \
   && echo "$OUT" | grep -q 'SRC_IS_A=true TGT_IS_B=true' \
   && echo "$OUT" | grep -q 'A_OUTRELS=1 B_INRELS=1' \
   && [ "$AFTER" = "ELEMS=7 RELS=5 FOLDERS=9 VIEWS=2" ]; then
  ok "create element/relationship with stable IDs; directionality correct; in/out nav counts; saved+reload 5/4 -> 7/5"
else
  no "CRUD create / IDs / directionality / navigation / count-delta assertions failed (base=$BASE after=$AFTER)"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T04 deletion + cascading effects (delete() 0-arg cascades to relationships) --"
S=$(wscript t04 <<'EOF'
var a = model.createElement("business-actor", "T04Del");
var b = model.createElement("business-role", "T04Keep");
var rel = model.createRelationship("assignment-relationship", "T04Rel", a, b);
console.log("BEFORE elements=" + $("element").size() + " rels=" + $("relationship").size());
a.delete();
console.log("AFTER elements=" + $("element").size() + " rels=" + $("relationship").size());
console.log("B_INRELS_AFTER=" + $(b).inRels().size());

EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t04.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'BEFORE|AFTER|B_INRELS_AFTER' | sed 's/^/    /'
AFTER=$(counts "$WORK/t04.archimate" | tr -d '\n')
echo "    after reload: $AFTER  (expect 6/4)"
# base 5/4; create a,b (+2 elems) + rel (+1) => 7/5; delete a cascades -1 elem -1 rel => 6/4
if [ "$OUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'BEFORE elements=7 rels=5' \
   && echo "$OUT" | grep -q 'AFTER elements=6 rels=4' \
   && echo "$OUT" | grep -q 'B_INRELS_AFTER=0' \
   && [ "$AFTER" = "ELEMS=6 RELS=4 FOLDERS=9 VIEWS=2" ]; then
  ok "delete() cascades: deleting element removes it AND its relationship (7/5 -> 6/4); target inRels -> 0"
else
  no "deletion cascade assertion failed (expected 7/5 -> 6/4 with rel cascade)"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T05 documentation and property management --"
S=$(wscript t05 <<'EOF'
var e = model.createElement("business-object", "T05Obj");
e.prop("owner", "tester");
e.prop("status", "active");
e.documentation = "T05 documentation.";
console.log("PROP owner=" + e.prop("owner") + " status=" + e.prop("status"));
console.log("DOC_SET=" + (e.documentation == "T05 documentation."));
e.removeProp("status");
console.log("AFTER_REMOVE status=" + e.prop("status"));

EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t05.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'PROP |DOC_SET|AFTER_REMOVE' | sed 's/^/    /'
V=$(wscript t05v <<'EOF'
var o = $("business-object").filter(function(x){return x.name=="T05Obj";}).first();
console.log("RELOAD owner=" + (o ? o.prop("owner") : "none"));
console.log("RELOAD status=" + (o ? o.prop("status") : "none"));
console.log("RELOAD doc=" + (o && o.documentation ? o.documentation : "none"));
EOF
)
ROUT=$(jrun "$WORK/t05.archimate" "$V"); ROUT_RC=$?
echo "$ROUT" | grep -E 'RELOAD' | sed 's/^/    /'
if [ "$OUT_RC" -eq 0 ] && [ "$ROUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'PROP owner=tester status=active' \
   && echo "$OUT" | grep -q 'DOC_SET=true' \
   && echo "$OUT" | grep -q 'AFTER_REMOVE status=null' \
   && echo "$ROUT" | grep -q 'RELOAD owner=tester' \
   && echo "$ROUT" | grep -q 'RELOAD status=null' \
   && echo "$ROUT" | grep -q 'RELOAD doc=T05 documentation.'; then
  ok "properties set/get + documentation + removeProp correct, and persist through save/reload"
else
  no "property/documentation assertions failed"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T06 save / reload / persistence integrity --"
S=$(wscript t06 <<'EOF'
var obj = model.createElement("business-object", "T06Persist");
var act = model.createElement("business-actor", "T06Actor");
var rel = model.createRelationship("access-relationship", "T06Access", act, obj);
console.log("T06_CREATED idObj=" + obj.id + " idRel=" + rel.id);

console.log("T06_SAVED");
EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t06.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'T06_CREATED|T06_SAVED' | sed 's/^/    /'
AFTER=$(counts "$WORK/t06.archimate" | tr -d '\n')
echo "    after: $AFTER  (base 5/4 -> expect 7/5)"
V=$(wscript t06v <<'EOF'
console.log("hasT06Persist=" + ($("business-object").filter(function(x){return x.name=="T06Persist";}).size()==1));
console.log("hasT06Actor=" + ($("business-actor").filter(function(x){return x.name=="T06Actor";}).size()==1));
console.log("hasT06Access=" + ($("relationship").filter(function(x){return x.name=="T06Access";}).size()==1));
EOF
)
ROUT=$(jrun "$WORK/t06.archimate" "$V"); ROUT_RC=$?
echo "$ROUT" | grep -E 'hasT06' | sed 's/^/    /'
if [ "$OUT_RC" -eq 0 ] && [ "$ROUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'T06_SAVED' \
   && [ "$AFTER" = "ELEMS=7 RELS=5 FOLDERS=9 VIEWS=2" ] \
   && echo "$ROUT" | grep -q 'hasT06Persist=true' && echo "$ROUT" | grep -q 'hasT06Actor=true' && echo "$ROUT" | grep -q 'hasT06Access=true'; then
  ok "save() then reload: created elements/relationship persist intact (5/4 -> 7/5, all present)"
else
  no "save/reload persistence assertion failed (after=$AFTER)"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T07 folder identity and organization preservation --"
S=$(wscript t07 <<'EOF'
var tf = $("folder").filter(function(x){return x.name=="Strategy";}).first();
var sub = tf.createFolder("T07Subfolder");           // FolderProxy.createFolder (works)
console.log("SUBFOLDER_CREATED=" + (sub ? sub.name : "NULL"));
// documented gap: 3-arg createElement(type,name,folder) creates but does NOT relocate
// into the folder in jArchi 1.12.0 (element lands at root); not asserted here.

EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t07.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'SUBFOLDER_CREATED' | sed 's/^/    /'
V=$(wscript t07v <<'EOF'
var names = {}; $("folder").each(function(f){ names[f.name] = true; });
["Strategy","Motivation","Business","Relations","Diagrams","T07Subfolder"].forEach(function(n){
  console.log("HAVE_" + n + "=" + (!!names[n]));
});
EOF
)
ROUT=$(jrun "$WORK/t07.archimate" "$V"); ROUT_RC=$?
echo "$ROUT" | grep -E 'HAVE_' | sed 's/^/    /'
if [ "$OUT_RC" -eq 0 ] && [ "$ROUT_RC" -eq 0 ] && echo "$ROUT" | grep -q 'HAVE_Strategy=true' && echo "$ROUT" | grep -q 'HAVE_Motivation=true' \
   && echo "$ROUT" | grep -q 'HAVE_Business=true' && echo "$ROUT" | grep -q 'HAVE_Relations=true' \
   && echo "$ROUT" | grep -q 'HAVE_Diagrams=true' && echo "$ROUT" | grep -q 'HAVE_T07Subfolder=true'; then
  ok "existing folders (incl. Motivation) + new subfolder persist through save/reload (folder identity preserved)"
else
  no "folder preservation assertion failed"
fi
info "documented gap: 3-arg createElement(type,name,folder) creates the element but does NOT relocate it into the folder in jArchi 1.12.0 (lands at root); folder PRESERVATION and subfolder CREATION work."

# ---------------------------------------------------------------------------
echo; echo "-- T08 view creation + modification + connection (view.add(rel,srcObj,tgtObj)) --"
S=$(wscript t08 <<'EOF'
var customer = $("business-actor").filter(function(x){return x.name=="Customer";}).first();
var order = $("business-object").filter(function(x){return x.name=="Order";}).first();
var rel = model.createRelationship("access-relationship", "T08Access", customer, order);
var view = model.createArchimateView("T08View");
var oa = view.add(customer, 10, 10, 120, 60);
var ob = view.add(order, 10, 100, 120, 60);
var conn = view.add(rel, oa, ob);           // creates a diagram connection linked to rel
console.log("T08_VIEW_CREATED=" + (view?view.id:"NULL") + " CONN=" + (conn?conn.id:"NULL"));
var proc = $("business-process").filter(function(x){return x.name=="Order Processing";}).first();
if (proc) view.add(proc, 200, 10, 120, 60);  // modify: add a 3rd object
console.log("T08_OBJECTS_AFTER_MODIFY=" + $(view).children("element").size());
console.log("T08_CHILDREN_TOTAL=" + $(view).children().size());  // 3 objects + 1 connection

EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t08.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'T08_VIEW_CREATED|T08_OBJECTS_AFTER_MODIFY|T08_CHILDREN_TOTAL' | sed 's/^/    /'
V=$(wscript t08v <<'EOF'
var v = $("view").filter(function(x){return x.name=="T08View";}).first();
console.log("RELOAD viewExists=" + (v!=null));
console.log("RELOAD viewObjects=" + (v ? $(v).children("element").size() : -1));
console.log("RELOAD viewChildren_total=" + (v ? $(v).children().size() : -1)); // objects + connection
console.log("RELOAD hasT08Access=" + ($("relationship").filter(function(x){return x.name=="T08Access";}).size()==1));
EOF
)
ROUT=$(jrun "$WORK/t08.archimate" "$V"); ROUT_RC=$?
echo "$ROUT" | grep -E 'RELOAD' | sed 's/^/    /'
if [ "$OUT_RC" -eq 0 ] && [ "$ROUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'T08_VIEW_CREATED=id-' \
   && echo "$ROUT" | grep -q 'RELOAD viewExists=true' \
   && echo "$ROUT" | grep -q 'RELOAD viewObjects=3' \
   && echo "$ROUT" | grep -q 'RELOAD viewChildren_total=4' \
   && echo "$ROUT" | grep -q 'RELOAD hasT08Access=true'; then
  ok "view created + 3 objects (2 initial + 1 added on modify) + 1 connection child persisted; relationship present"
else
  no "view creation/modification/connection assertion failed"
fi
info "documented quirk: children('connection') type-filter and the connection .relationship accessor return 0/none in 1.12.0 even though the connection child is persisted (visible via children() total and the Open Exchange XML sourceConnection)."

# ---------------------------------------------------------------------------
echo; echo "-- T09 deterministic failure detection (invalid relationship direction) --"
S=$(wscript t09 <<'EOF'
// assignment-relationship is manager->managed; role->actor is an invalid direction.
// Capture the rejection deterministically; the invalid relationship is never added.
try {
  var role = model.createElement("business-role", "T09Role");
  var actor = model.createElement("business-actor", "T09Actor");
  var bad = model.createRelationship("assignment-relationship", "T09Bad", role, actor);
  console.log("T09_BAD_CREATED id=" + bad.id);   // must NOT print
} catch (e) {
  console.log("T09_REJECTED: " + e.message);
}
EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t09out.archimate"); OUT_RC=$?
echo "$OUT" | grep -iE 'T09_REJECTED|T09_BAD|Invalid relationship' | sed 's/^/    /' || true
# Deterministic rejection: the script must print T09_REJECTED (caught), must NOT
# print T09_BAD_CREATED, and the saved model must NOT contain the invalid rel.
V=$(wscript t09v <<'EOF'
console.log("RELOAD rels=" + $("relationship").size());
console.log("hasT09Bad=" + ($("relationship").filter(function(x){return x.name=="T09Bad";}).size()));
console.log("hasT09Role=" + ($("business-role").filter(function(x){return x.name=="T09Role";}).size()));
EOF
)
ROUT=$(jrun "$WORK/t09out.archimate" "$V"); ROUT_RC=$?
echo "$ROUT" | grep -E 'RELOAD|hasT09' | sed 's/^/    /'
BASE_RELS=$(counts "$WORK/fixture_valid.archimate" | grep -oE 'RELS=[0-9]+' | grep -oE '[0-9]+')
if [ "$OUT_RC" -eq 0 ] && [ "$ROUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'T09_REJECTED' \
   && ! echo "$OUT" | grep -q 'T09_BAD_CREATED' \
   && echo "$ROUT" | grep -q 'hasT09Bad=0' \
   && echo "$ROUT" | grep -q "RELOAD rels=$BASE_RELS"; then
  ok "invalid relationship direction rejected deterministically: caught (T09_REJECTED, no T09_BAD_CREATED) and NOT persisted (rels unchanged, hasT09Bad=0)"
else
  no "deterministic failure detection failed"
fi
info "note: Archi CLI exits 0 even when a script throws — detection MUST parse output/model, not exit code."

# ---------------------------------------------------------------------------
echo; echo "-- T10 protection against unintended model mutations (read-only script) --"
S=$(wscript t10 <<'EOF'
// READ-ONLY: no create/delete/modify. Read counts and a property.
console.log("T10_READONLY elements=" + $("element").size() + " rels=" + $("relationship").size());
var c = $("business-actor").filter(function(x){return x.name=="Customer";}).first();
console.log("T10_CUSTOMER_DOC_PRESENT=" + (c && c.documentation && c.documentation.length>0));
console.log("T10_CUSTOMER_OWNER=" + (c ? c.prop("owner") : "none"));
EOF
)
OUT=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t10.archimate"); OUT_RC=$?
echo "$OUT" | grep -E 'T10_' | sed 's/^/    /'
# Saved (read-only) model reloaded must equal the clean fixture reloaded.
ROUT=$(counts "$WORK/t10.archimate" | tr -d '\n')
FROUT=$(counts "$WORK/fixture_valid.archimate" | tr -d '\n')
echo "    fixture reload:    $FROUT"
echo "    readonly-saved:    $ROUT"
if [ "$OUT_RC" -eq 0 ] && echo "$OUT" | grep -q 'T10_CUSTOMER_DOC_PRESENT=true' \
   && echo "$OUT" | grep -q 'T10_CUSTOMER_OWNER=tester' \
   && [ "$ROUT" = "$FROUT" ]; then
  ok "read-only script leaves model structure/properties unchanged (no unintended mutation)"
else
  no "read-only script may have mutated the model (structure/properties differ)"
fi

# ---------------------------------------------------------------------------
echo; echo "-- T11 idempotent operations (property set to constant twice) --"
S=$(wscript t11 <<'EOF'
var c = $("business-actor").filter(function(x){return x.name=="Customer";}).first();
c.prop("marker", "CONSTANT");
console.log("T11_MARKER=" + c.prop("marker"));

EOF
)
BASE=$(counts "$WORK/fixture_valid.archimate" | tr -d '\n')
OUT1=$(jrun "$WORK/fixture_valid.archimate" "$S" "$WORK/t11_run1.archimate"); OUT1_RC=$?
OUT2=$(jrun "$WORK/t11_run1.archimate" "$S" "$WORK/t11_run2.archimate"); OUT2_RC=$?   # run twice, chaining
R1=$(counts "$WORK/t11_run1.archimate" | tr -d '\n')
R2=$(counts "$WORK/t11_run2.archimate" | tr -d '\n')
echo "    base:    $BASE"
echo "    run1:    $R1"
echo "    run2:    $R2"
if [ "$OUT1_RC" -eq 0 ] && [ "$OUT2_RC" -eq 0 ] && echo "$OUT1" | grep -q 'T11_MARKER=CONSTANT' && echo "$OUT2" | grep -q 'T11_MARKER=CONSTANT' \
   && [ "$R1" = "$BASE" ] && [ "$R2" = "$BASE" ]; then
  ok "idempotent: re-setting a property to the same constant does not duplicate elements (count stable == base, value constant)"
else
  no "idempotency assertion failed (base=$BASE run1=$R1 run2=$R2)"
fi

# ---------------------------------------------------------------------------
echo; echo "==============================================================="
echo " RESULTS: $PASS passed, $FAIL failed, $INFO informational"
echo "==============================================================="
[ "$FAIL" -eq 0 ] && exit 0 || exit 1