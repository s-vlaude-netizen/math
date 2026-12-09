#!/bin/bash
# usage: run_k4.sh LOG PAR PROG N K1 K2   -> runs ./PROG N K for K in K1..K2 (PAR in parallel), appending result lines to LOG
log=$1; par=$2; prog=$3; n=$4; k1=$5; k2=$6
export LOGF=$log PROG=$prog NN=$n
seq $k1 $k2 | xargs -P "$par" -I{} bash -c 's=$(date +%s); r=$(./$PROG $NN {} | cut -c1-250); echo "$r wall $(( $(date +%s) - s )) s" >> "$LOGF"'
