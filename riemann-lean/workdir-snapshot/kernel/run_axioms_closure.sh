#!/bin/bash
# runs PrintAxioms and Closure.lean in the GRH project environment (clean env), logs to kernel/logs
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
cd /home/user/lsernau/grh-lean/grh-compact || exit 1
echo "== PrintAxioms $(date -u +%T)"
time /home/user/lsernau/run.sh $G 12000 1800 lake env lean scripts/PrintAxioms.lean 2>&1
echo "== Closure $(date -u +%T)"
time /home/user/lsernau/run.sh $G 12000 1800 lake env lean /home/user/lsernau/kernel/Closure.lean 2>&1
echo "== done $(date -u +%T)"
