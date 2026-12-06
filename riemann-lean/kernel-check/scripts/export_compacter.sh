#!/bin/bash
# exports the five theorems of the compacted project Main and everything they depend on, with the same exporter and the same command as export_main.sh
# (lean4export v4.35.0) to kernel/compacter/export_main.ndjson, then prints its sha256 next to the original's.
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
cd /home/user/lsernau/grh-lean/grh-compacter || exit 1
echo "== export start $(date -u +%T)"
/home/user/lsernau/run.sh $G 14500 7200 bash -c 'exec lake env /home/user/leanprover/lean4export/.lake/build/bin/lean4export Main -- riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive > /home/user/lsernau/kernel/compacter/export_main.ndjson' 2>&1
echo "== export end $(date -u +%T)"
ls -la /home/user/lsernau/kernel/compacter/export_main.ndjson
sha256sum /home/user/lsernau/kernel/compacter/export_main.ndjson | tee /home/user/lsernau/kernel/compacter/export_main.ndjson.sha256
echo "original: $(cat /home/user/lsernau/kernel/export_main.ndjson.sha256)"
