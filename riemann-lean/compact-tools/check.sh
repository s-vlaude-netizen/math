#!/bin/bash
# check.sh FILE.lean ...   compile each file (paths relative to the project folder, e.g. src/Lib/X.lean) against the existing .olean files
# with the project's options; prints OK or the error messages.  A file whose imports were edited needs those imports rebuilt first (lk build <Module>).
here=$(cd "$(dirname "$0")" && pwd)
LSERNAU=${LSERNAU:-$HOME/lsernau}; PROJ=${PROJ:-$LSERNAU/grh-lean/grh-compacter}
rc=0
for f in "$@"; do
  s=$(date +%s)
  out=$(cd "$PROJ" && "$here/lk" lean "$f" 2>&1); r=$?
  e=$(date +%s)
  if [ $r -ne 0 ] || echo "$out" | grep -q "error"; then
    echo "FAIL $f ($((e-s)) s)"; echo "$out" | grep -v "^warning: .*module system" | grep -A6 -E "error" | head -${MAXERR:-40}; rc=1
  else echo "OK   $f ($((e-s)) s)"; fi
done
exit $rc
