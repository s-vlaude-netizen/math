#!/bin/bash
# independent re-computation (binsums_check, residue classes mod 8191) of n = 56..60, then binsums + binsums_check for n = 61..64
cd "$(dirname "$0")"
for n in 60 59 58 57 56; do
  s=$(date +%s); r=$(./binsums_check $n 2); echo "$r wall $(( $(date +%s) - s )) s" >> check_56_64.log
done
for n in 61 62 63 64; do
  s=$(date +%s); r=$(./binsums $n 100 2 | tr '\n' ' '); echo "$r wall $(( $(date +%s) - s )) s" >> run_61_64.log
  s=$(date +%s); r=$(./binsums_check $n 2); echo "$r wall $(( $(date +%s) - s )) s" >> check_56_64.log
done
