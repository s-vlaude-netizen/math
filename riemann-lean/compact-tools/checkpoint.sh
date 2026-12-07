#!/bin/bash
# checkpoint.sh: write the patch (pristine compacter -> current working copy) and the campaign results into riemann-lean/compact-log/ of this repo.
# Usage: compact-tools/checkpoint.sh      (run from anywhere; folders default to the layout used by lk)
LSERNAU=${LSERNAU:-$HOME/lsernau}
PROJ=${PROJ:-$LSERNAU/grh-lean/grh-compacter}
CAMP=${CAMP:-$LSERNAU/grh-lean/golf-campaign}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$HERE/../compact-log
mkdir -p "$OUT"
BASE=$(git -C "$PROJ" rev-list --max-parents=0 HEAD | tail -1)      # the pristine commit
git -C "$PROJ" diff "$BASE" -- src > "$OUT/golf.patch"
cp "$CAMP/results.tsv" "$OUT/results.tsv"
awk -F'\t' '{s+=$2} END{printf "files processed: %d, characters saved: %d\n", NR, s}' "$CAMP/results.tsv" > "$OUT/summary.txt"
git -C "$PROJ" diff "$BASE" --shortstat -- src >> "$OUT/summary.txt"
cat "$OUT/summary.txt"
