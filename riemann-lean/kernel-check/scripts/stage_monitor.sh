#!/bin/bash
# usage: stage_monitor.sh OUTFILE PATTERN_OF_PARENT_PID_CMD : logs start/end time and peak RSS of every checker process started below the comparator
out=$1; parent=$2
declare -A start peak name
while pgrep -f "$parent" > /dev/null; do
  for p in $(pgrep -f 'bin/(leanchecker-paranoid|leanchecker|lean4lean|nanoda_bin|con-leche|con-ron|leanexport)( |$)' ); do
    c=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | cut -c1-110); [ -z "$c" ] && continue
    case "$c" in *bwrap*) continue;; esac
    r=$(awk '/VmRSS/{print int($2/1024)}' /proc/$p/status 2>/dev/null); [ -z "$r" ] && continue
    if [ -z "${start[$p]}" ]; then start[$p]=$SECONDS; name[$p]="$c"; peak[$p]=0; echo "$(date -u +%T) START pid $p: $c" >> $out; fi
    [ "$r" -gt "${peak[$p]}" ] && peak[$p]=$r
  done
  for p in "${!start[@]}"; do
    if [ ! -d /proc/$p ]; then echo "$(date -u +%T) END   pid $p after $((SECONDS-${start[$p]})) s, peak RSS ${peak[$p]} MB: ${name[$p]}" >> $out; unset start[$p]; fi
  done
  sleep 3
done
echo "$(date -u +%T) comparator ended" >> $out
