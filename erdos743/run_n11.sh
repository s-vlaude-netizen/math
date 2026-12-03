#!/bin/bash
# n = 11 tree packing verification: 4 parallel parts, every packing re-verified inside tpc; a hashed 1/1000 sample of the packings is dumped for the independent checker
cd "$(dirname "$0")"
for p in 0 1 2 3; do
  ./tpc 11 $p 4 out/dump11_part$p.bin 1000 > out/n11_part$p.log 2>&1 &
done
wait
