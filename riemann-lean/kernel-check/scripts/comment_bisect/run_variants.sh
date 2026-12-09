#!/bin/bash
# Compile each variant file with the options of the project's lakefile.toml and keep the output.
# usage: PROJ=/path/to/grh-compact OUTDIR=/path/to/variants ./run_variants.sh NAME...     (OUTDIR/NAME.lean -> OUTDIR/NAME.out)
# PROJ must be a built project (its .lake/packages provide Mathlib); `lake env` supplies LEAN_PATH. About 1 min per file, 6.5 GB peak (memory-mapped .olean files).
: "${PROJ:?set PROJ}"; : "${OUTDIR:?set OUTDIR}"
cd "$PROJ" || exit 1
for v in "$@"; do
  S=$(date +%s)
  lake env lean --tstack=400000 -DautoImplicit=false -DrelaxedAutoImplicit=false -DmaxSynthPendingDepth=3 \
       -Dpp.unicode.fun=true -DmaxHeartbeats=4000000 "$OUTDIR/$v.lean" > "$OUTDIR/$v.out" 2>&1
  echo "$v: $(( $(date +%s) - S )) s, error lines: $(grep -c 'error' "$OUTDIR/$v.out")"
done
