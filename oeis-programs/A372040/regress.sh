#!/bin/bash
# Regression test of a solver against the 13 published terms of A372040: for each n, "none" at K = a(n)-1 and "exists" at K = a(n).
# usage: regress.sh PROG   (PROG = sqsum | sqsum2 | sqsum4; sqsum4 accepts the same "n K" arguments)
prog=$1
a=(0 2 3 5 8 12 18 22 34 40 62 76 85 134)
for n in $(seq 1 13); do
  for K in $(( ${a[$n]} - 1 )) ${a[$n]}; do
    [ $K -lt $n ] && { echo "n=$n K=$K skipped (K < n)"; continue; }
    r=$(./$prog $n $K | head -1 | cut -c1-120)
    echo "n=$n K=$K: $r"
  done
done
