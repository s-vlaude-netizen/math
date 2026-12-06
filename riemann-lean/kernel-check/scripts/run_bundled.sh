#!/bin/bash
# usage: run_bundled.sh TOOL EXPORT.ndjson [args...]  -> runs one of the checkers bundled in the Lean 4.35.0 toolchain (con-leche, con-ron) on an export file
# clean environment, memory/time guard (RSS 15000 MB, 3 h)
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
TC=/home/user/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0
TOOL=$1; EXP=$2; shift 2
echo "== $TOOL start $(date -u +%T)  export $EXP  args: $*"
time env -i HOME=/home/user/lsernau/home PATH=/usr/bin:/bin LANG=C.UTF-8 $G 15000 10800 $TC/bin/$TOOL "$@" "$EXP" 2>&1
echo "== $TOOL end $(date -u +%T)"
