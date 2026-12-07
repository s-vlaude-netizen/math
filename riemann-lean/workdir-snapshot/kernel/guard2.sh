#!/bin/bash
# usage: guard2.sh PID MAXMB TIMEOUT_S : kill PID if its RSS exceeds MAXMB or it runs longer than TIMEOUT_S; logs to stdout; exits when PID is gone
pid=$1; max=$2; tmo=$3; peak=0; t0=$SECONDS
while kill -0 $pid 2>/dev/null; do
  r=$(ps -o rss= -p $pid 2>/dev/null | tr -d ' '); [ -n "$r" ] && [ "$r" -gt "$peak" ] && peak=$r
  if [ $((peak/1024)) -gt $max ]; then echo "GUARD2: killed $pid, RSS above $max MB"; kill -9 $pid; break; fi
  if [ $((SECONDS-t0)) -gt $tmo ]; then echo "GUARD2: killed $pid after $tmo s"; kill -9 $pid; break; fi
  sleep 2
done
echo "GUARD2: pid $pid gone at $(date -u +%T), peak RSS $((peak/1024)) MB, watched $((SECONDS-t0)) s"
