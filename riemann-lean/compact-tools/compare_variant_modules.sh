#!/bin/bash
# compare_variant_modules.sh PROJ VARIANT_SRC Module/Path ...
# Recompiles each module from VARIANT_SRC/<Module/Path>.lean exactly as Lake did in the finished build PROJ (using the setup file Lake saved), then compares the constants of the result
# with the built ones (types, values, binder names; source offsets in `mdata` and in `_auto_N` ignored, see ConstDump.lean). One line per module; exit 1 if any module differs or fails.
# Example: compare_variant_modules.sh ~/lsernau/grh-lean/grh-compacter ~/lsernau/grh-lean/grh-readable/src Lib/General/LinearAlgebra/Base
L=${LSERNAU:-$HOME/lsernau}
TC=$L/.elan/toolchains/leanprover--lean4---v4.35.0
HERE=$(cd "$(dirname "$0")" && pwd)
PROJ=$(cd "$1" && pwd); SRC=$(cd "$2" && pwd); shift 2
export PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
cd "$PROJ" || exit 1
LP=$(lake env printenv LEAN_PATH) || exit 1
mkdir -p "$W/farm"; cp -rs "$PROJ/.lake/build/lib/lean/." "$W/farm/"     # symlinks, so that single modules can be shadowed
bad=0
for M in "$@"; do
  mkdir -p "$W/out/$(dirname "$M")"
  if ! LEAN_PATH=$LP lean -R src --tstack=400000 "$SRC/$M.lean" -o "$W/out/$M.olean" -i "$W/out/$M.ilean" --setup ".lake/build/ir/$M.setup.json" --json > "$W/log" 2>&1; then
    echo "$M: compile failed"; bad=1; continue
  fi
  cp --remove-destination "$W/out/$M.olean" "$W/farm/$M.olean"
  # Lean prints its error messages on stdout, so a dump only counts if lean exited 0 and printed one line per constant
  if ! LEAN_PATH=$LP lean --run "$HERE/ConstDump.lean" "${M//\//.}" > "$W/base" 2>/dev/null || ! LEAN_PATH=$W/farm:$LP lean --run "$HERE/ConstDump.lean" "${M//\//.}" > "$W/var" 2>/dev/null \
     || ! grep -q ' [0-9][0-9]*\( AUTO\)\?$' "$W/base"; then
    echo "$M: dump failed"; bad=1; continue
  fi
  k=$(diff "$W/base" "$W/var" | grep -c '^<')
  echo "$M: $(wc -l < "$W/base") constants ($(grep -c ' AUTO$' "$W/base") auto-parameter), $k differ"
  [ "$k" != 0 ] && bad=1
done
exit $bad
