#!/bin/bash
# exports the five theorems of Main and everything they depend on (lean4export v4.35.0) to kernel/export_main.ndjson
G="$(dirname "$0")/guard.sh"
cd ${LSERNAU:-$HOME/lsernau}/grh-lean/grh-compact || exit 1
echo "== export start $(date -u +%T)"
${LSERNAU:-$HOME/lsernau}/run.sh $G 14500 7200 bash -c 'exec lake env $HOME/leanprover/lean4export/.lake/build/bin/lean4export Main -- riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive > ${LSERNAU:-$HOME/lsernau}/kernel/export_main.ndjson' 2>&1
echo "== export end $(date -u +%T)"
ls -la ${LSERNAU:-$HOME/lsernau}/kernel/export_main.ndjson
