#!/bin/bash
# usage: run_verify_compare.sh CHALLENGE.ndjson SOLUTION.ndjson   (clean environment, memory/time guard)
G="$(dirname "$0")/guard.sh"
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
echo "== verify-compare start $(date -u +%T)  challenge $1  solution $2"
env -i HOME=${LSERNAU:-$HOME/lsernau}/home PATH=/usr/bin:/bin LANG=C.UTF-8 $G 9000 3600 $TC/bin/lean --run ${LSERNAU:-$HOME/lsernau}/kernel/verify/VerifyCompare.lean "$1" "$2" 2>&1
echo "== verify-compare end $(date -u +%T)"
