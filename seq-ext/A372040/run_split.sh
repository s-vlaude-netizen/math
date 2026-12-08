#!/bin/bash
# usage: run_split.sh PROG n K M PAR LOG [order]
# Runs ./PROG n K <order> R M for R = 0..M-1 (PAR at a time) and appends one result line per share to LOG.
# For sqsum2 / sqsum (arguments "n K asc|desc R M"). The shares together are the whole search: "none" in all M shares = no n-set in {1..K}.
prog=$1; n=$2; K=$3; M=$4; par=$5; log=$6; order=${7:-asc}
export PROG=$prog NN=$n KK=$K MM=$M LOGF=$log ORD=$order
seq 0 $((M-1)) | xargs -P "$par" -I{} bash -c 's=$(date +%s); r=$(./$PROG $NN $KK $ORD {} $MM | cut -c1-250); echo "share {}/$MM: $r wall $(( $(date +%s) - s )) s" >> "$LOGF"'
echo "all $M shares finished $(date -u +%H:%M:%S) UTC" >> "$log"
