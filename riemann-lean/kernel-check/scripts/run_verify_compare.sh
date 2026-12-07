#!/bin/bash
# usage: run_verify_compare.sh CHALLENGE.ndjson SOLUTION.ndjson
# Runs scripts/VerifyCompare.lean (Lake.Check.compareAt + checkAxioms of the Lean 4.35.0 toolchain, the same functions `lake comparator` calls)
# on two exports produced by `leanexport`.  Interpreted by `lean --run`, so slow (about 45 min and 7.5 GB for the 5 GB solution export);
# guard.sh kills it above 12 GB RSS.  Paths: set TC (toolchain) and HOME_DIR (an empty home) as needed.
TC=${TC:-${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0}
HERE=$(cd "$(dirname "$0")" && pwd)
echo "== verify-compare start $(date -u +%T)  challenge $1  solution $2"
env -i HOME=${HOME_DIR:-/tmp/emptyhome} PATH=/usr/bin:/bin LANG=C.UTF-8 $TC/bin/lean --run "$HERE/VerifyCompare.lean" "$1" "$2" 2>&1 &
pid=$!
"$HERE/guard.sh" $pid 12500 7200 &
wait $pid
echo "== verify-compare end $(date -u +%T)"
