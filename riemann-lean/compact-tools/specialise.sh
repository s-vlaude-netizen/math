#!/bin/bash
# usage: specialise.sh PROJECT_DIR OUTDIR   -> runs Specialise.lean on a built project (a folder with lakefile.toml and .lake/build); writes OUTDIR/spec.tsv and OUTDIR/dup_defs.tsv.
# Needs the whole built project in memory (about an `import Mathlib` plus the project): do not run it next to a build or a kernel stage.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TC=${LEAN_TOOLCHAIN:-$HOME/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0}
export PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin
PROJ=$(cd "$1" && pwd) || exit 1
mkdir -p "$2" && OUT=$(cd "$2" && pwd)
bash "$HERE/warm_cache.sh"
find "$PROJ/.lake/build/lib/lean" -type f -name '*.olean' -print0 | xargs -0 -P 96 -n 8 cat > /dev/null
cd "$PROJ" || exit 1
LP=$(lake env printenv LEAN_PATH) || exit 1
ulimit -s unlimited 2>/dev/null
OUTDIR="$OUT" LEAN_PATH=$LP lean --tstack=1000000 "$HERE/Specialise.lean"
