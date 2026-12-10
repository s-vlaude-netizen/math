#!/bin/bash
# usage: PROJ=dir LOG=dir [OUT=dir] [REF=file] edition_chain.sh
# Build, `lake build Challenge`, axiom check and hash-only export of an edition folder (a copy of the record tree with other sources, e.g. only comments
# added).  Resumable: every finished stage leaves stage_<name>.done in LOG.  The verdict goes to $LOG/edition_result.txt.  If the export hashes are
# byte-identical to REF (default: the hashes of the verified round-3 tree) the kernel verdicts of that tree carry over to the edition; otherwise the edition
# needs its own run of the kernel stages (final_pipeline.sh with PROJ and LOG set).
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
KC=$HERE/../kernel-check/scripts
P=${PROJ:?set PROJ}
LOG=${LOG:?set LOG}
OUT=${OUT:-$LOG/export}
REF=${REF:-$L/kernel/record/comparator_exports.sha256}
mkdir -p "$LOG" "$OUT"
say() { echo "== $* ($(date -u +%F\ %T))" | tee -a "$LOG/pipeline.log"; }
res() { echo "$*" | tee -a "$LOG/edition_result.txt"; }
stage() { local n=$1; shift
  if [ -e "$LOG/stage_$n.done" ]; then say "stage $n: done before, skipped"; return 0; fi
  say "stage $n: start"
  if "$@"; then touch "$LOG/stage_$n.done"; say "stage $n: ok"; return 0; else say "stage $n: FAILED"; return 1; fi; }
st_build() { "$HERE/warm_cache.sh"; PROJ=$P BUILD_MEM_GB=${BUILD_MEM_GB:-10} "$KC/build_compacter.sh" >> "$LOG/build.log" 2>&1
  tail -n 40 "$LOG/build.log" | grep -E '^== build end' | tee -a "$LOG/pipeline.log"
  tail -n 40 "$LOG/build.log" | grep -q 'lake exit code 0'; }
st_challenge() { PROJ=$P "$HERE/lk" build Challenge > "$LOG/challenge.log" 2>&1; }
st_axioms() { PROJ=$P "$HERE/lk" env lean scripts/PrintAxioms.lean > "$LOG/axioms.log" 2>&1
  cat "$LOG/axioms.log" | tee -a "$LOG/pipeline.log"
  [ "$(grep -c 'depends on axioms: \[propext, Classical.choice, Quot.sound\]' "$LOG/axioms.log")" = 5 ] && ! grep -q sorryAx "$LOG/axioms.log"; }
st_export() { PROJ=$P OUT=$OUT REF=$REF "$KC/export_record.sh" > "$LOG/export.log" 2>&1; [ "$(grep -c '^RESULT' "$LOG/export.log")" = 1 ]; }
stage build     st_build     || { res "BUILD FAILED (see $LOG/build.log)"; grep -E 'error' "$LOG/build.log" | head -20 | tee -a "$LOG/edition_result.txt"; exit 2; }
res "build of $P: lake exit code 0"
stage challenge st_challenge || { res "lake build Challenge FAILED"; exit 2; }
stage axioms    st_axioms    || { res "AXIOM CHECK FAILED (see $LOG/axioms.log)"; exit 2; }
res "axioms of the five theorems: propext, Classical.choice, Quot.sound only"
stage export    st_export    || { res "EXPORT FAILED (see $LOG/export.log)"; exit 2; }
res "$(grep '^RESULT' "$LOG/export.log")"
res "export hashes: $(tr '\n' ' ' < "$OUT/comparator_exports.sha256" | cut -c1-400)"
say "edition chain finished"
