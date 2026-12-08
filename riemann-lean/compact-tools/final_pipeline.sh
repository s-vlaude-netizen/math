#!/bin/bash
# usage: final_pipeline.sh      (run it only after both golf campaigns have stopped)
# 1. commits the working tree in the local git of the working copy,  2. full `lake build` (clean environment, memory-fenced),  3. `lake build Challenge`,
# 4. #print axioms of the five theorems,  5. exports Challenge and Main through sha256sum and compares the hashes with the ones stored for grh-compacter
#    before the notation-level golf.  Writes everything into $LSERNAU/grh-lean/final-verify/ and a short verdict into final_result.txt there.
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
KC=$HERE/../kernel-check/scripts
P=${PROJ:-$L/grh-lean/grh-compacter}
LOG=$L/grh-lean/final-verify
mkdir -p "$LOG"
say() { echo "== $* ($(date -u +%T))" | tee -a "$LOG/pipeline.log"; }
if pgrep -f '^python3 .*campaign\.py' >/dev/null || pgrep -f '^python3 .*golf\.py' >/dev/null || pgrep -f 'lean --json' >/dev/null; then
  echo "a golf campaign is still running; stop it first (touch STOP in its state folder)"; exit 1
fi
: > "$LOG/final_result.txt"
say "commit of the working tree"
git -C "$P" add -A src && git -C "$P" commit -q -m "golf campaign: final state before the full rebuild" ; git -C "$P" log --oneline | head -1 | tee -a "$LOG/pipeline.log"
say "full build"
BUILD_MEM_GB=${BUILD_MEM_GB:-10} "$KC/build_compacter.sh" > "$LOG/build.log" 2>&1
grep -E '^== build (start|end)' "$LOG/build.log" | tee -a "$LOG/pipeline.log"
rc=$(grep -oE 'lake exit code [0-9]+' "$LOG/build.log" | tail -1 | grep -oE '[0-9]+$')
echo "build exit code: ${rc:-unknown}" | tee -a "$LOG/final_result.txt"
if [ "${rc:-1}" != 0 ]; then say "BUILD FAILED"; grep -E 'error' "$LOG/build.log" | head -20 | tee -a "$LOG/final_result.txt"; exit 2; fi
grep -cE '^(warning|error)' "$LOG/build.log" | sed 's/^/warnings+errors in the build log: /' | tee -a "$LOG/final_result.txt"
say "lake build Challenge"
PROJ=$P "$HERE/lk" build Challenge > "$LOG/challenge.log" 2>&1; echo "challenge exit code: $?" | tee -a "$LOG/final_result.txt"
say "print axioms"
( cd "$P" && PROJ=$P "$HERE/lk" env lean scripts/PrintAxioms.lean ) > "$LOG/axioms.log" 2>&1
cat "$LOG/axioms.log" | tee -a "$LOG/final_result.txt"
say "export (kept on disk) and hash comparison"
avail=$(df -BM --output=avail "$L" | tail -1 | tr -dc 0-9)
echo "free disk before the export: ${avail} MB" | tee -a "$LOG/pipeline.log"
if [ "${avail:-0}" -lt 7500 ] && [ -f "$L/kernel/exportcmp/comparator_solution_export.ndjson" ]; then
  # the original grh-compact's solution export (5.2 GB) is only needed for the old comparison compacter-vs-original; its sha256 stays in exportcmp/comparator_exports.sha256
  echo "deleting the original's solution export to make room (hash kept in exportcmp/comparator_exports.sha256)" | tee -a "$LOG/pipeline.log"
  rm -f "$L/kernel/exportcmp/comparator_solution_export.ndjson"
fi
KEEP=1 PROJ=$P "$KC/export_record.sh" > "$LOG/export.log" 2>&1
grep -E '^(RESULT|[0-9a-f]{64})' "$LOG/export.log" | tee -a "$LOG/final_result.txt"
if grep -q 'BYTE-IDENTICAL' "$LOG/export.log"; then
  echo "exports byte-identical to the compacter's: the earlier kernel verdicts carry over verbatim" | tee -a "$LOG/final_result.txt"
else
  say "exports differ: running the complete kernel chain (lake comparator from the two export files)"
  "$KC/run_integrated.sh" "$L/kernel/record/comparator_challenge_export.ndjson" "$L/kernel/record/comparator_solution_export.ndjson" > "$LOG/comparator_integrated.log" 2>&1
  grep -E 'Your solution is okay|accepts the solution|accepted|checked [0-9]+ declarations|exit code|rejected|error' "$LOG/comparator_integrated.log" | tail -25 | tee -a "$LOG/final_result.txt"
fi
say "pipeline finished"
cp "$LOG/final_result.txt" "$HERE/../compact-log/final_result.txt"
tail -n 6 "$LOG/build.log" > "$HERE/../compact-log/build_tail.txt"
