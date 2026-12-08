#!/bin/bash
# usage: after_pass2.sh "YYYY-MM-DD HH:MM"    (UTC cutoff)
# Waits until both golf campaigns have finished or the cutoff has passed (then touches STOP in both state folders), waits for the lean workers to end,
# and then runs final_pipeline.sh (full rebuild, axioms, export hashes).  Meant to be started with `setsid nohup`.
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
CAMP=$L/grh-lean/golf-campaign; OPN=$L/grh-lean/golf-campaign-opn
CUT=$(date -u -d "$1" +%s) || exit 1
echo "after_pass2: cutoff $1 UTC, started $(date -u +%F\ %T)"
until grep -q 'campaign finished' "$OPN/campaign.out" 2>/dev/null; do
  if [ "$(date +%s)" -ge "$CUT" ]; then touch "$CAMP/STOP" "$OPN/STOP"; echo "after_pass2: cutoff reached, STOP files written $(date -u +%T)"; break; fi
  sleep 30
done
t0=$SECONDS
while pgrep -f '^python3 .*campaign\.py' >/dev/null || pgrep -f 'lean --json' >/dev/null; do
  [ $((SECONDS - t0)) -gt 2400 ] && { echo "after_pass2: campaign processes still alive after 40 min, giving up"; exit 3; }
  sleep 20
done
echo "after_pass2: campaigns ended $(date -u +%T); starting final_pipeline.sh"
exec "$HERE/final_pipeline.sh"
