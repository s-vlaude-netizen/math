#!/bin/bash
# checkpoint.sh: write the patch (pristine compacter -> current working copy) and the campaign results into riemann-lean/compact-log/ of this repo.
# Usage: compact-tools/checkpoint.sh      (run from anywhere; folders default to the layout used by lk)
LSERNAU=${LSERNAU:-$HOME/lsernau}
PROJ=${PROJ:-$LSERNAU/grh-lean/grh-compacter}
CAMP=${CAMP:-$LSERNAU/grh-lean/golf-campaign}
CAMP2=${CAMP2:-$LSERNAU/grh-lean/golf-campaign-opn}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$HERE/../compact-log
mkdir -p "$OUT"
BASE=$(git -C "$PROJ" rev-list --max-parents=0 HEAD | tail -1)      # the pristine commit
git -C "$PROJ" diff "$BASE" -- src > "$OUT/golf.patch"
cp "$CAMP/results.tsv" "$OUT/results.tsv"
[ -s "$CAMP2/results.tsv" ] && cp "$CAMP2/results.tsv" "$OUT/results_opn.tsv"
N1=$(awk 'END{print NR}' "$CAMP/results.tsv"); N2=$([ -s "$CAMP2/results.tsv" ] && awk 'END{print NR}' "$CAMP2/results.tsv" || echo 0)
TOT=$(cat "$CAMP/results.tsv" "$CAMP2/results.tsv" 2>/dev/null | awk -F'\t' '{s+=$2} END{print s+0}')
echo "files processed: pass 1 $N1, pass 2 $N2; characters saved: $TOT" > "$OUT/summary.txt"
git -C "$PROJ" diff "$BASE" --shortstat -- src >> "$OUT/summary.txt"
echo "(the campaign counts above are before revert_dangerous.py; the net saving of the final tree is 8,220 non-whitespace characters, see COMPACT_LOG.md section 6a)" >> "$OUT/summary.txt"
cat "$OUT/summary.txt"
