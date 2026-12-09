#!/bin/bash
# runs PrintAxioms and Closure.lean in the GRH project environment (clean env), logs to kernel/logs
G="$(dirname "$0")/guard.sh"
cd ${LSERNAU:-$HOME/lsernau}/grh-lean/grh-compact || exit 1
echo "== PrintAxioms $(date -u +%T)"
time ${LSERNAU:-$HOME/lsernau}/run.sh $G 12000 1800 lake env lean scripts/PrintAxioms.lean 2>&1
echo "== Closure $(date -u +%T)"
time ${LSERNAU:-$HOME/lsernau}/run.sh $G 12000 1800 lake env lean ${LSERNAU:-$HOME/lsernau}/kernel/Closure.lean 2>&1
echo "== done $(date -u +%T)"
