#!/bin/bash
# usage: final_pipeline.sh      (run it only after both golf campaigns have stopped)
# Resumable: every finished stage leaves a marker stage_<name>.done in the log folder and is skipped when the script is started again (after a restart of the
# container, say).  Stages: commit of the working tree (local git of the working copy); full `lake build` (clean environment, memory-fenced; Lake itself resumes);
# `lake build Challenge`; #print axioms of the five theorems; export of Challenge and Main through sha256sum, kept on disk, compared with the hashes stored for
# grh-compacter before the notation-level golf; if they differ (expected: editing a file shifts macro-scope numbers in binder names), the comparator's kernels on
# the two export files, in separate runs, one kernel each (nanoda 0.4.33, con-ron, con-leche, nanoda 0.4.19, Lean's own kernel, lean4lean).
# Everything goes to $LSERNAU/grh-lean/final-verify/ (override with LOG); the verdict to final_result.txt there and, at the end, into compact-log/.
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
KC=$HERE/../kernel-check/scripts
P=${PROJ:-$L/grh-lean/grh-compacter}
LOG=${LOG:-$L/grh-lean/final-verify}
TC=$L/.elan/toolchains/leanprover--lean4---v4.35.0
AMMKRN=${AMMKRN:-$(dirname "$(readlink -f "$L")")/ammkrn}
NANODA=$AMMKRN/nanoda_lib/target/release/nanoda_bin
mkdir -p "$LOG"
say() { echo "== $* ($(date -u +%F\ %T))" | tee -a "$LOG/pipeline.log"; }
res() { echo "$*" | tee -a "$LOG/final_result.txt"; }
stage() { local n=$1; shift
  if [ -e "$LOG/stage_$n.done" ]; then say "stage $n: done before, skipped"; return 0; fi
  say "stage $n: start"
  if "$@"; then touch "$LOG/stage_$n.done"; say "stage $n: ok"; return 0; else say "stage $n: FAILED"; return 1; fi; }

st_commit() { git -C "$P" add -A src; git -C "$P" commit -q -m "golf campaign: final state before the full rebuild" ; git -C "$P" log --oneline | head -1 | tee -a "$LOG/pipeline.log"; true; }
st_build() { BUILD_MEM_GB=${BUILD_MEM_GB:-10} "$KC/build_compacter.sh" >> "$LOG/build.log" 2>&1
  tail -n 40 "$LOG/build.log" | grep -E '^== build end' | tee -a "$LOG/pipeline.log"
  tail -n 40 "$LOG/build.log" | grep -q 'lake exit code 0'; }
st_challenge() { PROJ=$P "$HERE/lk" build Challenge > "$LOG/challenge.log" 2>&1; }
st_axioms() { PROJ=$P "$HERE/lk" env lean scripts/PrintAxioms.lean > "$LOG/axioms.log" 2>&1
  cat "$LOG/axioms.log" | tee -a "$LOG/pipeline.log"
  [ "$(grep -c 'depends on axioms: \[propext, Classical.choice, Quot.sound\]' "$LOG/axioms.log")" = 5 ] && ! grep -q sorryAx "$LOG/axioms.log"; }
st_export() {
  local avail; avail=$(df -BM --output=avail "$L" | tail -1 | tr -dc 0-9)
  echo "free disk before the export: ${avail} MB" | tee -a "$LOG/pipeline.log"
  if [ "${avail:-0}" -lt 7500 ] && [ -f "$L/kernel/exportcmp/comparator_solution_export.ndjson" ]; then
    # the original grh-compact's solution export (5.2 GB) was only needed for the old comparison compacter-vs-original; its sha256 stays in exportcmp/comparator_exports.sha256
    echo "deleting the original's solution export to make room (hash kept in exportcmp/comparator_exports.sha256)" | tee -a "$LOG/pipeline.log"
    rm -f "$L/kernel/exportcmp/comparator_solution_export.ndjson"
  fi
  KEEP=1 PROJ=$P "$KC/export_record.sh" > "$LOG/export.log" 2>&1
  [ "$(grep -c '^RESULT' "$LOG/export.log")" = 1 ] && [ "$(stat -c %s "$L/kernel/record/comparator_solution_export.ndjson")" -gt 4000000000 ]; }
mkcfg() { # name, external kernels (JSON object body)
  cat > "$LOG/cfg_$1.json" <<EOT
{"challenge_module":"Challenge","solution_module":"Main",
 "theorem_names":["riemannHypothesis","riemannZeta_eq_zero_re","LFunction_ne_zero_of_half_lt_re","LFunction_eq_zero_re","LFunction_eq_zero_re_of_isPrimitive"],
 "definition_names":[],"permitted_axioms":["propext","Quot.sound","Classical.choice"],
 "external_kernels":{$2}}
EOT
}
kernels() { # name, kernels JSON; runs the comparator from the two export files, success iff it says "Your solution is okay!"
  mkcfg "$1" "$2"
  "$KC/run_integrated.sh" "$L/kernel/record/comparator_challenge_export.ndjson" "$L/kernel/record/comparator_solution_export.ndjson" "$LOG/cfg_$1.json" > "$LOG/comparator_$1.log" 2>&1
  grep -E 'Your solution is okay|accepts the solution|accepted|checked [0-9]+ declarations|lake exit code|rejected|error' "$LOG/comparator_$1.log" | tail -12 | tee -a "$LOG/final_result.txt"
  grep -q 'Your solution is okay!' "$LOG/comparator_$1.log"; }
st_k1() { kernels K1 "\"1-nanoda-0.4.33-built-here\":[\"$NANODA\"]"; }
st_k3() { kernels K3 "\"3-con-ron\":[\"$TC/bin/con-ron\"]"; }
st_k4() { kernels K4 "\"4-con-leche\":[\"$TC/bin/con-leche\"]"; }
st_k2() { kernels K2 "\"2-nanoda_bin-0.4.19-bundled\":[\"$TC/bin/nanoda_bin\"]"; }
st_kL() { kernels KL ""; }       # no external kernel: the comparator runs Lean's own kernel (leanchecker --from-export) last
st_k5() { kernels K5 "\"5-lean4lean\":[\"$TC/bin/lean4lean\",\"--import\"]"; }

if pgrep -f '^python3 .*campaign\.py' >/dev/null || pgrep -f '^python3 .*golf\.py' >/dev/null || pgrep -f 'lean --json' >/dev/null; then
  echo "a golf campaign is still running; stop it first (touch STOP in its state folder)"; exit 1
fi
touch "$LOG/final_result.txt"
stage commit    st_commit    || exit 2
stage build     st_build     || { res "BUILD FAILED (see $LOG/build.log)"; grep -E 'error' "$LOG/build.log" | head -20 | tee -a "$LOG/final_result.txt"; exit 2; }
res "build: ok ($(grep -c '^warning' "$LOG/build.log") warning lines in the log)"
stage challenge st_challenge || { res "lake build Challenge FAILED"; exit 2; }
stage axioms    st_axioms    || { res "AXIOM CHECK FAILED (see $LOG/axioms.log)"; exit 2; }
res "axioms of the five theorems: propext, Classical.choice, Quot.sound only"
stage export    st_export    || { res "EXPORT FAILED (see $LOG/export.log)"; exit 2; }
grep -E '^(RESULT|[0-9a-f]{64})' "$LOG/export.log" | tee -a "$LOG/final_result.txt"
if grep -q 'BYTE-IDENTICAL' "$LOG/export.log"; then
  res "exports byte-identical to the compacter's: the earlier kernel verdicts carry over verbatim"
else
  # one kernel per comparator run, so that a restart of the machine costs at most one run; the quick independent kernels first, the two long ones last
  for k in k1 k3 k4 k2 kL k5; do
    stage $k st_$k || { res "kernel stage $k FAILED (see $LOG/comparator_${k^^}.log)"; exit 3; }
  done
  res "ALL KERNEL STAGES ACCEPTED the export of the further compacted tree"
fi
say "pipeline finished"
cp "$LOG/final_result.txt" "$HERE/../compact-log/final_result.txt"
tail -n 6 "$LOG/build.log" > "$HERE/../compact-log/build_tail.txt"
