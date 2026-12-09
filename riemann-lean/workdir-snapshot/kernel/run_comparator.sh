#!/bin/bash
# usage: run_comparator.sh PROJECTDIR CONFIG.json [extra lake comparator args]
# Runs the official `lake comparator --paranoid` of the Lean 4.35.0 toolchain (builds + exports challenge and solution inside a bwrap sandbox,
# compares the five statements, checks the axioms, then runs: external kernels of the config, leanchecker-paranoid, lean4lean, nanoda_bin, con-leche, con-ron and Lean's own kernel).
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
P=$1; C=$2; shift 2
cd "$P" || exit 1
echo "== comparator start $(date -u +%T) in $P with $C"
cat "$C"
time ${LSERNAU:-$HOME/lsernau}/run.sh env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake comparator --config "$C" --paranoid "$@" 2>&1
rc=$?
echo "== comparator end $(date -u +%T) lake exit code $rc"
