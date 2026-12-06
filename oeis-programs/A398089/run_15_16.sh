#!/bin/bash
# a(15), a(16) with the Lucy + Min_25 program (Lucy part single-threaded, Min_25 part with 2 threads)
cd "$(dirname "$0")"
for n in 15 16; do
  { date -u +"start %F %T"; time ./loesch $n 2; date -u +"end %F %T"; } >> res_${n}.log 2>&1
done
