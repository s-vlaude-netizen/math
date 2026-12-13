#!/bin/bash
# usage: cones.sh PROJECT_DIR OUT.tsv   -> runs Cones.lean on a built project (a folder with lakefile.toml and .lake/build) and writes the tab separated closures to OUT.tsv.
# Needs the built project's modules in memory (about the size of an `import Mathlib` plus the project): do not run it next to a build or a kernel check.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TC=${LEAN_TOOLCHAIN:-$HOME/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0}
export PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin
PROJ=$(cd "$1" && pwd) || exit 1
OUT=$(realpath -m "$2")
bash "$HERE/warm_cache.sh"
find "$PROJ/.lake/build/lib/lean" -type f -name '*.olean' -print0 | xargs -0 -P 96 -n 8 cat > /dev/null    # the project's own modules too (cold disk after a restart)
cd "$PROJ" || exit 1
LP=$(lake env printenv LEAN_PATH) || exit 1
ulimit -s unlimited 2>/dev/null
LEAN_PATH=$LP lean --run --tstack=1000000 "$HERE/Cones.lean" "$OUT"
