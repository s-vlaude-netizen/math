#!/bin/bash
# usage: run_specs.sh LOGFILE PARALLEL spec...   where spec = "n:K:order"; each result line is appended to LOGFILE
log=$1; par=$2; shift 2
export LOGF=$log
printf '%s\n' "$@" | xargs -P "$par" -I{} bash -c 'IFS=: read n K o <<< "{}"; s=$(date +%s); r=$(./sqsum2 $n $K $o | cut -c1-250); echo "$r wall $(( $(date +%s) - s )) s" >> "$LOGF"'
