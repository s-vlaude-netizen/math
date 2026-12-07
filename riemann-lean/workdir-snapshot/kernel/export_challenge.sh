#!/bin/bash
# exports the five statements of Challenge.lean (proofs are `sorry`) and their dependencies to kernel/export_challenge.ndjson
G="$(dirname "$0")/guard.sh"
cd ${LSERNAU:-$HOME/lsernau}/grh-lean/grh-compact || exit 1
echo "== export start $(date -u +%T)"
${LSERNAU:-$HOME/lsernau}/run.sh $G 14500 3600 bash -c 'exec lake env $HOME/leanprover/lean4export/.lake/build/bin/lean4export Challenge -- riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive > ${LSERNAU:-$HOME/lsernau}/kernel/export_challenge.ndjson' 2>&1
echo "== export end $(date -u +%T)"
ls -la ${LSERNAU:-$HOME/lsernau}/kernel/export_challenge.ndjson
