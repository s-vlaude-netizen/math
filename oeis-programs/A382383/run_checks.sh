#!/bin/bash
# usage: run_checks.sh SCRATCH n1 n2 ...   -> independent check for each n (needs ./nvar_check and nvar_check.py)
sp=$1; shift
for n in "$@"; do
  s=$(date +%s)
  ./nvar_check $n $sp/chk_$n.bin > /dev/null && r=$(python3 -I nvar_check.py $sp/chk_$n.bin)
  echo "n=$n independent: $r (wall $(( $(date +%s) - s )) s)"
  rm -f $sp/chk_$n.bin
done
