#!/bin/bash
# usage: final_pipeline.sh      (run it only after both golf campaigns have stopped)
# Resumable: every finished stage leaves a marker stage_<name>.done in the log folder and is skipped when the script is started again (after a restart of the
# container, say).  Stages: commit of the working tree (local git of the working copy); full `lake build` (clean environment, memory-fenced; Lake itself resumes);
# `lake build Challenge`; #print axioms of the five theorems; export of Challenge and Main through sha256sum, kept on disk, compared with the hashes stored for
# grh-compacter before the notation-level golf; if they differ (expected: editing a file shifts macro-scope numbers in binder names), the comparator's kernels on
# the two export files: one comparator run with nanoda 0.4.33 (it also runs Lean's own kernel), con-ron, con-leche and lean4lean each on the export file, and at the very
# end the complete comparator run with all of them (about 3 h).
# Everything goes to $LSERNAU/grh-lean/final-verify/ (override with LOG); the verdict to final_result.txt there and, at the end, into compact-log/.
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
KC=$HERE/../kernel-check/scripts
P=${PROJ:-$L/grh-lean/grh-compacter}
LOG=${LOG:-$L/grh-lean/final-verify}
KREC=${KREC:-$L/kernel/record}   # folder of the export files and their hashes (give an edition its own folder)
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
  KEEP=1 PROJ=$P OUT=$KREC "$KC/export_record.sh" > "$LOG/export.log" 2>&1
  [ "$(grep -c '^RESULT' "$LOG/export.log")" = 1 ] && [ "$(stat -c %s "$KREC/comparator_solution_export.ndjson")" -gt 4000000000 ]; }
mkcfg() { # name, external kernels (JSON object body)
  cat > "$LOG/cfg_$1.json" <<EOT
{"challenge_module":"Challenge","solution_module":"Main",
 "theorem_names":["riemannHypothesis","riemannZeta_eq_zero_re","LFunction_ne_zero_of_half_lt_re","LFunction_eq_zero_re","LFunction_eq_zero_re_of_isPrimitive"],
 "definition_names":[],"permitted_axioms":["propext","Quot.sound","Classical.choice"],
 "external_kernels":{$2}}
EOT
}
kernels() { # name, kernels JSON; runs the comparator from the two export files, success iff it says "Your solution is okay!"
  # (the comparator always runs Lean's own kernel last, about 70 minutes, so every run costs that much on top of its external kernels)
  mkcfg "$1" "$2"
  while pgrep -f "cfg_$1.json" >/dev/null; do sleep 30; done      # a run of this very configuration that outlived a restart of this script: wait for it
  if ! grep -q 'Your solution is okay!' "$LOG/comparator_$1.log" 2>/dev/null; then
    "$KC/run_integrated.sh" "$KREC/comparator_challenge_export.ndjson" "$KREC/comparator_solution_export.ndjson" "$LOG/cfg_$1.json" > "$LOG/comparator_$1.log" 2>&1
  fi
  grep -E 'Your solution is okay|accepts the solution|accepted|checked [0-9]+ declarations|lake exit code|rejected|error' "$LOG/comparator_$1.log" | tail -12 | tee -a "$LOG/final_result.txt"
  grep -q 'Your solution is okay!' "$LOG/comparator_$1.log"; }
direct() { # name, success regex, tool, extra args: one bundled checker straight on the solution export (no statement check, no Lean kernel)
  local n=$1 re=$2; shift 2
  "$KC/run_bundled.sh" "$1" "$KREC/comparator_solution_export.ndjson" "${@:2}" > "$LOG/direct_$n.log" 2>&1
  grep -E "$re" "$LOG/direct_$n.log" | tail -2 | tee -a "$LOG/final_result.txt"
  grep -qE "$re" "$LOG/direct_$n.log"; }
# k1: statement comparison + axiom check + nanoda 0.4.33 + Lean's own kernel (leanchecker --from-export), one `lake comparator` run
st_k1() { kernels K1 "\"1-nanoda-0.4.33-built-here\":[\"$NANODA\"]"; }
# d3, d4, d5: the other independent kernels, each straight on the export file (minutes, minutes, about 70 minutes), so that a restart costs little
st_d3() { direct d3 'accepted [0-9]+ declarations \(--verified\)' con-ron --verified; }
st_d4() { direct d4 'accepted [0-9]+ declarations \(--verified\)' con-leche --verified; }
st_d5() { direct d5 '^checked [0-9]+ declarations' lean4lean --import; }
# full: the complete comparator verdict, all five external kernels and Lean's own, in one run (about 3 hours: the last, most exposed stage)
st_full() { kernels FULL "\"1-nanoda-0.4.33-built-here\":[\"$NANODA\"],\"2-nanoda_bin-0.4.19-bundled\":[\"$TC/bin/nanoda_bin\"],\"3-con-ron\":[\"$TC/bin/con-ron\"],\"4-con-leche\":[\"$TC/bin/con-leche\"],\"5-lean4lean\":[\"$TC/bin/lean4lean\",\"--import\"]"; }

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
  for k in k1 d3 d4 d5; do
    stage $k st_$k || { res "kernel stage $k FAILED (see $LOG/comparator_${k^^}.log or direct_$k.log)"; exit 3; }
  done
  res "KERNEL STAGES ACCEPTED the export of the further compacted tree: nanoda 0.4.33 and Lean's own kernel (lake comparator, with the statement comparison and the axiom check), con-ron, con-leche, lean4lean (each on the export file)"
  stage full st_full || { res "the complete comparator run (all kernels in one) did not finish ok (see $LOG/comparator_FULL.log)"; exit 3; }
  res "COMPLETE COMPARATOR RUN ok: Your solution is okay! (nanoda 0.4.33, nanoda_bin 0.4.19, con-ron, con-leche, lean4lean, Lean's own kernel)"
fi
say "pipeline finished"
CL=${COMPACT_LOG_DIR:-$HERE/../compact-log}      # round 2 sets COMPACT_LOG_DIR so that the results of round 1 in compact-log/ stay as they are
mkdir -p "$CL"
cp "$LOG/final_result.txt" "$CL/final_result.txt"
tail -n 6 "$LOG/build.log" > "$CL/build_tail.txt"
