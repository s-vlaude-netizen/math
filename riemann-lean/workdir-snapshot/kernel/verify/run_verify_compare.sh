#!/bin/bash
# usage: run_verify_compare.sh CHALLENGE.ndjson SOLUTION.ndjson   (clean environment, memory/time guard)
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
TC=/home/user/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0
echo "== verify-compare start $(date -u +%T)  challenge $1  solution $2"
env -i HOME=/home/user/lsernau/home PATH=/usr/bin:/bin LANG=C.UTF-8 $G 9000 3600 $TC/bin/lean --run /home/user/lsernau/kernel/verify/VerifyCompare.lean "$1" "$2" 2>&1
echo "== verify-compare end $(date -u +%T)"
