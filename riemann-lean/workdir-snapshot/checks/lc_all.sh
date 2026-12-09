#!/bin/bash
# Replay the declarations of every module of the compact edition (src/**) through Lean's kernel with leanchecker, one module per process, 4 at a time.
cd ${LSERNAU:-$HOME/lsernau}/grh-lean/grh-compact/src || exit 2
find . -name '*.lean' | sed 's#^\./##; s#\.lean$##; s#/#.#g' | sort > ${LSERNAU:-$HOME/lsernau}/checks/modules.txt
echo "modules: $(wc -l < ${LSERNAU:-$HOME/lsernau}/checks/modules.txt)   start $(date -u +%H:%M:%S)"
: > ${LSERNAU:-$HOME/lsernau}/checks/lc_results.txt
nice -n 5 xargs -a ${LSERNAU:-$HOME/lsernau}/checks/modules.txt -P 4 -n 1 ${LSERNAU:-$HOME/lsernau}/checks/lc_one.sh >> ${LSERNAU:-$HOME/lsernau}/checks/lc_results.txt
echo "end $(date -u +%H:%M:%S)   OK=$(grep -c '^OK' ${LSERNAU:-$HOME/lsernau}/checks/lc_results.txt)   FAIL=$(grep -c '^FAIL' ${LSERNAU:-$HOME/lsernau}/checks/lc_results.txt)"
grep '^FAIL' ${LSERNAU:-$HOME/lsernau}/checks/lc_results.txt | head -20
