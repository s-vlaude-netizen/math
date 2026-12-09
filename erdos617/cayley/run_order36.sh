#!/bin/bash
# usage: ./run_order36.sh r maxnodes [timeout_seconds]   -- run the exact Cayley search on every group table in tables/
r=${1:-6}; maxn=${2:-100000000}; to=${3:-900}
for t in tables/*.txt; do
  n=$(basename $t .txt)
  echo "=== $n"
  timeout $to ./cayley_balanced $t $r $maxn 2>&1 | tail -12
done
