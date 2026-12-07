#!/bin/bash
# usage: run_nanoda.sh CONFIG.json  -> checks the export file named in the config with nanoda (clean environment, memory/time guard)
G="$(dirname "$0")/guard.sh"
CFG=$1
echo "== nanoda start $(date -u +%T)  config $CFG"
cat "$CFG"
time env -i HOME=${LSERNAU:-$HOME/lsernau}/home PATH=/usr/bin:/bin LANG=C.UTF-8 $G 15000 21600 $HOME/ammkrn/nanoda_lib/target/release/nanoda_bin "$CFG" 2>&1
echo "== nanoda end $(date -u +%T)"
