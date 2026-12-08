#!/bin/bash
# usage: run_integrated.sh CHALLENGE.ndjson SOLUTION.ndjson [CONFIG.json]   (default config: comparator_full.json next to the kernel folder)
# One complete `lake comparator` verdict from two export files (no project needed): statement comparison, axiom check, then the kernels of
# comparator_full.json in name order (nanoda_bin, con-ron, con-leche, lean4lean), then Lean's own `leanchecker --from-export` (always last).
# Prints "Your solution is okay!" only if all of them accept.  (leanchecker-paranoid is left out here: it already accepted this export, see KERNEL_CHECK.md.)
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
K=${LSERNAU:-$HOME/lsernau}/kernel
cd $K || exit 1
echo "== integrated comparator start $(date -u +%T): challenge $1 solution $2"
CFG=${3:-$K/comparator_full.json}
cat "$CFG"
${LSERNAU:-$HOME/lsernau}/run.sh env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake comparator --config "$CFG" --challenge-from-export "$1" --solution-from-export "$2" 2>&1
echo "== integrated comparator lake exit code $? at $(date -u +%T)"
