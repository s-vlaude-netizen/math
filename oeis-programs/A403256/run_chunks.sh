#!/bin/bash
# usage: run_chunks.sh LOG N PREF CHUNKS THREADS [FIRST LAST]   runs ./permsp2 N PREF k CHUNKS for k = FIRST..LAST (default all), one after the other,
# appends each result line (with wall time) to LOG; chunks already present in LOG are skipped, so the script can be restarted.
log=$1; n=$2; pref=$3; chunks=$4; thr=$5; first=${6:-0}; last=${7:-$((chunks-1))}
for k in $(seq $first $last); do
  if grep -q "^n=$n PREF=$pref tasks=[0-9]* chunk=$k/$chunks " "$log" 2>/dev/null; then continue; fi
  s=$(date +%s)
  r=$(OMP_NUM_THREADS=$thr ./permsp2 $n $pref $k $chunks)
  echo "$r wall $(( $(date +%s) - s )) s" >> "$log"
done
