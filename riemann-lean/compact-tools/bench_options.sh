#!/bin/bash
# bench_options.sh PROJECT_DIR SRC_FILE... : wall time of `lean` on each file with option variants (base, no linters, profiler on)
# PROJECT_DIR is a built project (its .lake/build holds the oleans of the file's imports); SRC_FILEs are relative to it, e.g. src/New/Rows/HeckeValueHeight.lean
# Run it with nothing else on the machine; it uses the Lean of the project's toolchain from ~/lsernau/.elan.
set -u
P=$1; shift
export PATH=~/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0/bin:$PATH
cd "$P" || exit 1
BASE="--tstack=400000 -DautoImplicit=false -DrelaxedAutoImplicit=false -DmaxSynthPendingDepth=3 -Dpp.unicode.fun=true -DmaxHeartbeats=4000000"
for f in "$@"; do
  for v in base nolint prof base nolint; do
    case $v in base) X="";; nolint) X="-Dlinter.all=false";; prof) X="-Dprofiler=true -Dprofiler.threshold=200";; esac
    s=$(date +%s.%N)
    lake env lean $BASE $X "$f" > /dev/null 2>&1
    rc=$?
    e=$(date +%s.%N)
    awk -v v=$v -v f="$f" -v s=$s -v e=$e -v rc=$rc 'BEGIN{printf "%-7s %6.1f s  rc=%d  %s\n", v, e-s, rc, f}'
  done
done
