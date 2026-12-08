#!/bin/bash
# usage: make_record_src.sh      Builds ../grh-record-src/ from ../grh-compacter-src/ (project files, licence, scripts) and the final src/ of the working copy.
# Env: PROJ (working copy, default $LSERNAU/grh-lean/grh-compacter).  The README of the new folder is written by hand afterwards (it carries the verdict).
set -e
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
P=${PROJ:-$L/grh-lean/grh-compacter}
OLD=$HERE/../grh-compacter-src
NEW=$HERE/../grh-record-src
[ -d "$P/src" ] || { echo "no $P/src" >&2; exit 1; }
if [ -d "$NEW" ]; then keep=$(mktemp); [ -f "$NEW/README.md" ] && cp "$NEW/README.md" "$keep"; rm -rf "$NEW"; else keep=; fi
mkdir -p "$NEW"
( cd "$OLD" && tar cf - --exclude=./src --exclude=./README.md . ) | ( cd "$NEW" && tar xf - )
mkdir -p "$NEW/src"
( cd "$P/src" && find . -type f -name '*.lean' -print0 | tar cf - --null -T - ) | ( cd "$NEW/src" && tar xf - )
[ -n "$keep" ] && [ -s "$keep" ] && cp "$keep" "$NEW/README.md"; [ -n "$keep" ] && rm -f "$keep"
# the file lists must agree with grh-compacter-src, and the three statement files must be identical
diff <(cd "$OLD/src" && find . -type f | sort) <(cd "$NEW/src" && find . -type f | sort) && echo "file lists agree: $(cd "$NEW/src" && find . -type f | wc -l) files"
for f in src/Statements.lean src/Main.lean Challenge.lean; do cmp "$OLD/$f" "$NEW/$f" && echo "identical: $f"; done
python3 -I "$HERE/metrics.py" "$NEW/src"
