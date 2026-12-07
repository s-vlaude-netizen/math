#!/bin/bash
# usage: guard.sh MAXMB TIMEOUT_S cmd... : run cmd; kill it if its RSS exceeds MAXMB or it runs longer than TIMEOUT_S; prints peak RSS and the time
max=$1; tmo=$2; shift 2
"$@" &
pid=$!; peak=0; t0=$SECONDS
while kill -0 $pid 2>/dev/null; do
  r=$(ps -o rss= -p $pid 2>/dev/null | tr -d ' '); [ -n "$r" ] && [ "$r" -gt "$peak" ] && peak=$r
  if [ $((peak/1024)) -gt $max ]; then echo "GUARD: killed, RSS above $max MB"; kill -9 $pid; break; fi
  if [ $((SECONDS-t0)) -gt $tmo ]; then echo "GUARD: killed after $tmo s"; kill -9 $pid; break; fi
  sleep 1
done
wait $pid 2>/dev/null; rc=$?
echo "[exit $rc, peak RSS $((peak/1024)) MB, $((SECONDS-t0)) s]"
