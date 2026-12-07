#!/bin/bash
# exports the five statements of Challenge.lean (proofs are `sorry`) and their dependencies to kernel/export_challenge.ndjson
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
cd /home/user/lsernau/grh-lean/grh-compact || exit 1
echo "== export start $(date -u +%T)"
/home/user/lsernau/run.sh $G 14500 3600 bash -c 'exec lake env /home/user/leanprover/lean4export/.lake/build/bin/lean4export Challenge -- riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive > /home/user/lsernau/kernel/export_challenge.ndjson' 2>&1
echo "== export end $(date -u +%T)"
ls -la /home/user/lsernau/kernel/export_challenge.ndjson
