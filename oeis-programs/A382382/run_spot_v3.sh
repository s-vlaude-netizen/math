#!/bin/bash
# cross-check of var4's exhaustive "none" results by the older, less aggressively pruned var3 (no length bounds, no mirror reduction) on selected exact k
cd "$(dirname "$0")"
for k in 80 90 100 110 120 128; do
  s=$(date +%s); r=$(./var3 10 $k | cut -c1-250); echo "$r wall $(( $(date +%s) - s )) s" >> res_n10_v3_spot.log
done
