#!/bin/bash
# a(n) with both programs (independent implementations), n given as arguments; logs res_<prog>_<n>.log
cd "$(dirname "$0")"
for n in "$@"; do
  { date -u +"start %F %T"; time ./loesch $n 2; date -u +"end %F %T"; } > res_p1_${n}.log 2>&1 &
  { date -u +"start %F %T"; time ./loesch2 $n 2; date -u +"end %F %T"; } > res_p2_${n}.log 2>&1 &
  wait
done
