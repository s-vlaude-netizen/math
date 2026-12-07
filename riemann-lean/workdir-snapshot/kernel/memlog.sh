#!/bin/bash
# usage: memlog.sh OUTFILE [INTERVAL_S] : appends "time used_MB avail_MB top-3 processes by RSS" until the file STOP-memlog exists next to OUTFILE
out=$1; iv=${2:-15}
while [ ! -e "$(dirname $out)/STOP-memlog" ]; do
  printf '%s used=%s avail=%s | %s\n' "$(date -u +%T)" "$(free -m | awk '/Mem:/{print $3}')" "$(free -m | awk '/Mem:/{print $7}')" \
    "$(ps -eo rss=,comm= --sort=-rss | head -3 | awk '{printf "%s:%dMB ", $2, $1/1024}')" >> "$out"
  sleep $iv
done
