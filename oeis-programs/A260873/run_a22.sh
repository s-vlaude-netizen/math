#!/bin/bash
# a(22) of A260873: sieve over the 21 known terms with R = 5 * t_21 (log: sieve_a22.log)
cd "$(dirname "$0")"
s=$(date +%s)
OMP_NUM_THREADS=2 ./lexmean 5 1 2 4 8 16 32 104 321 1010 3056 9477 29437 91060 286574 919633 2967499 10043936 40000426 115370650 439284730 1525404652 > sieve_a22.log 2>&1
echo "wall $(( $(date +%s) - s )) s" >> sieve_a22.log
