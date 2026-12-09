#!/bin/bash
# usage: run_sweep.sh FROM TO THREADS LOG  -> ./primrel256 n THREADS -v for n = FROM..TO, appends output + wall time to LOG (skips n already present)
cd "$(dirname "$0")"
for n in $(seq $1 $2); do
  if grep -q "^n=$n count=" "$4" 2>/dev/null; then continue; fi
  s=$(date +%s)
  ./primrel256 $n $3 -v >> "$4"
  echo "   wall $(( $(date +%s) - s )) s" >> "$4"
done
