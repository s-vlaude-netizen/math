#!/bin/bash
# usage: run_nanoda.sh CONFIG.json  -> checks the export file named in the config with nanoda (clean environment, memory/time guard)
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
CFG=$1
echo "== nanoda start $(date -u +%T)  config $CFG"
cat "$CFG"
time env -i HOME=/home/user/lsernau/home PATH=/usr/bin:/bin LANG=C.UTF-8 $G 15000 21600 /home/user/ammkrn/nanoda_lib/target/release/nanoda_bin "$CFG" 2>&1
echo "== nanoda end $(date -u +%T)"
