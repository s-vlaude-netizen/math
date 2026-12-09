#!/bin/bash
# Negative controls for the statement comparison and the axiom check of `lake comparator` (native, from the two export files; no kernels are started
# when the comparison fails).  usage: run_controls.sh   (from any directory; writes logs/comparator_control_*.log)
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
K=${LSERNAU:-$HOME/lsernau}/kernel
cd $K || exit 1
run() {  # name challenge solution
  echo "== control $1 start $(date -u +%T): challenge $2 solution $3" | tee $K/logs/comparator_control_$1.log
  ${LSERNAU:-$HOME/lsernau}/run.sh env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake comparator --config $K/comparator_paranoid.json --challenge-from-export $2 --solution-from-export $3 >> $K/logs/comparator_control_$1.log 2>&1
  echo "== control $1 lake exit code $? at $(date -u +%T)" | tee -a $K/logs/comparator_control_$1.log
}
case "$1" in
  mutated) run mutated_statement $K/exportcmp/challenge_mutated_2to3.ndjson $K/exportcmp/comparator_solution_export.ndjson ;;
  mutated_small) run mutated_statement_vs_challenge $K/exportcmp/challenge_mutated_2to3.ndjson $K/exportcmp/comparator_challenge_export.ndjson ;;
  sorry)   run challenge_as_solution $K/exportcmp/comparator_challenge_export.ndjson $K/exportcmp/comparator_challenge_export.ndjson ;;
  *) echo "usage: $0 mutated|mutated_small|sorry"; exit 2 ;;
esac
