#!/bin/bash
# periodic_push.sh [MINUTES]: every MINUTES (default 60) write a checkpoint (patch + results of the golf campaign) into riemann-lean/compact-log/ of this
# repository and push it to the development branch, so that a reset of the container cannot lose the work.  Stops when the file STOP_PUSH exists
# next to this script.  Best effort: errors are ignored and tried again at the next round.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
BRANCH=${BRANCH:-ccr-dc987561-gkuljz}
EVERY=${1:-60}
while [ ! -e "$HERE/STOP_PUSH" ]; do
    "$HERE/checkpoint.sh" > /dev/null 2>&1
    git -C "$REPO" add riemann-lean/compact-log riemann-lean/compact-tools > /dev/null 2>&1
    if ! git -C "$REPO" diff --cached --quiet; then
        S=$(head -1 "$HERE/../compact-log/summary.txt")
        git -C "$REPO" commit -q -m "compact-log: checkpoint of the golf campaign ($S)

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012fG6WaCYEpznhJh1aAQAFu" > /dev/null 2>&1
        for t in 1 2 3 4; do git -C "$REPO" push -q origin HEAD:"$BRANCH" > /dev/null 2>&1 && break; sleep $((t * 20)); done
    fi
    for ((i = 0; i < EVERY; i++)); do [ -e "$HERE/STOP_PUSH" ] && break; sleep 60; done
done
