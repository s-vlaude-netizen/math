#!/bin/bash
# usage: [KEEP=1] export_compacter.sh
# Exports the five theorems of the compacted project Main and everything they depend on with lean4export v4.35.0 (same command as export_main.sh),
# streams it through sha256sum (file kept only with KEEP=1) and prints the hash next to the original's (export_main.ndjson.sha256).
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
OUT=/home/user/lsernau/kernel/compacter
mkdir -p $OUT
cd /home/user/lsernau/grh-lean/grh-compacter || exit 1
echo "== export start $(date -u +%T)"
rm -f $OUT/export_main.sha.tmp
if [ -n "$KEEP" ]; then sink="tee $OUT/export_main.ndjson | sha256sum"; else sink="sha256sum"; fi
/home/user/lsernau/run.sh $G 14500 7200 bash -c "exec lake env /home/user/leanprover/lean4export/.lake/build/bin/lean4export Main -- riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive > >($sink > $OUT/export_main.sha.tmp)" 2>&1
for i in $(seq 1 60); do [ -s $OUT/export_main.sha.tmp ] && break; sleep 1; done
echo "$(cut -d' ' -f1 $OUT/export_main.sha.tmp)  export_main.ndjson" | tee $OUT/export_main.ndjson.sha256
echo "== export end $(date -u +%T)"
echo "original: $(cat /home/user/lsernau/kernel/export_main.ndjson.sha256)"
if [ "$(cut -d' ' -f1 $OUT/export_main.ndjson.sha256)" = "$(cut -d' ' -f1 /home/user/lsernau/kernel/export_main.ndjson.sha256)" ]; then echo "RESULT: lean4export output of the compacter is BYTE-IDENTICAL to the original's"; else echo "RESULT: the exports DIFFER"; fi
