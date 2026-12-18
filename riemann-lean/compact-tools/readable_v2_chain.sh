#!/bin/bash
# usage: [SRCPROJ=dir] [DST=dir] [LOG=dir] [V0LOG=dir] [KREC=dir] [GLOSSARY=file] [FIXUPS=file] readable_v2_chain.sh
# Version 2 of the readable edition = version 1 (verified: build, export hashes, six kernels) plus a second round of functional names (maps/functional_glossary_v2.tsv:
# Hecke, Weil, Tate, Hodge and part of Bessel).  Same stages as readable_v1_chain.sh (resumable: stage_<name>.done in $LOG; the kernel stages are those of final_pipeline.sh):
#   v0       the v1 chain has to be finished (its stage_export.done is looked for in $V0LOG)
#   rename   name map from the exact references (.ilean files) of the v1 build; rename_consts.py on the code; rename_docs.py on the comments; apply_fixups.py; leftover_scan.py
#   keep     the .ilean files of v1 and the name map are copied to $LOG (the v1 build is deleted next to make room for v2)
#   project  $DST = copy of the v1 project with the standard lakefile, the renamed tree as src and the shared package folder
#   free     delete the v1 build folder (about 8 GB; the disk has no room for two builds)
#   then final_pipeline.sh on $DST: build, Challenge, axioms, export kept in $KREC, and, because the export differs from the record tree's, all kernels.
L=${LSERNAU:-$HOME/lsernau}
HERE=$(cd "$(dirname "$0")" && pwd)
SRCPROJ=${SRCPROJ:-$L/grh-lean/grh-readable-v1}
DST=${DST:-$L/grh-lean/grh-readable-v2}
LOG=${LOG:-$L/grh-lean/final-verify-readable-v2}
V0LOG=${V0LOG:-$L/grh-lean/final-verify-readable-v1}
KREC=${KREC:-$L/kernel/readable-v2}
GLOSSARY=${GLOSSARY:-$HERE/../maps/functional_glossary_v2.tsv}
FIXUPS=${FIXUPS:-$HERE/../maps/rename_fixups_v2.tsv}
B=$SRCPROJ/.lake/build/lib/lean
[ -d "$B" ] || B=$LOG/v0_ileans   # the free stage deletes the v0 build; the copy kept by the keep stage has the same .ilean files
mkdir -p "$LOG" "$KREC"
say() { echo "== $* ($(date -u +%F\ %T))" | tee -a "$LOG/pipeline.log"; }
res() { echo "$*" | tee -a "$LOG/chain_result.txt"; }
stage() { local n=$1; shift
  if [ -e "$LOG/stage_$n.done" ]; then say "stage $n: done before, skipped"; return 0; fi
  say "stage $n: start"
  if "$@"; then touch "$LOG/stage_$n.done"; say "stage $n: ok"; return 0; else say "stage $n: FAILED"; return 1; fi; }

st_v0() { [ -e "$V0LOG/stage_export.done" ] && [ -e "$V0LOG/stage_full.done" ]; }
st_rename() {
  python3 -I "$HERE/make_name_map.py" "$GLOSSARY" "$B" "$SRCPROJ/src" "$LOG/names.map.tsv" "$LOG/names.table.tsv" > "$LOG/make_name_map.log" 2>&1 || return 1
  rm -rf "$LOG/renamed_code" "$LOG/renamed_src"
  python3 -I "$HERE/rename_consts.py" "$SRCPROJ/src" "$B" "$LOG/names.map.tsv" "$LOG/renamed_code" > "$LOG/rename.log" 2>&1 || return 1
  grep -q 'problems: 0' "$LOG/rename.log" || return 1
  python3 -I "$HERE/rename_docs.py" "$LOG/renamed_code" "$LOG/renamed_src" "$LOG/names.map.tsv" > "$LOG/rename_docs.log" 2>&1 || return 1
  # longer names move text to the right and Lean's parser compares columns (a `let` whose arguments stand on the next line): cut such lines so that the text below keeps its columns
  python3 -I "$HERE/layout_scan.py" "$SRCPROJ/src" "$LOG/renamed_src" --fix > "$LOG/layout.log" 2>&1 || { tail -n 20 "$LOG/layout.log" | tee -a "$LOG/pipeline.log"; return 1; }
  python3 -I "$HERE/apply_fixups.py" "$LOG/renamed_src" "$FIXUPS" > "$LOG/fixups.log" 2>&1 || return 1
  # no old name may be left in the code (only `haar`, which Mathlib has too); a miss would be a compile error hours later
  python3 -I "$HERE/leftover_scan.py" "$LOG/renamed_src" "$LOG/names.map.tsv" --allow=haar > "$LOG/leftover.log" 2>&1 || { head -n 20 "$LOG/leftover.log" | tee -a "$LOG/pipeline.log"; return 1; }
  cat "$LOG/make_name_map.log" "$LOG/rename.log" "$LOG/rename_docs.log" "$LOG/layout.log" "$LOG/fixups.log" "$LOG/leftover.log" | tail -n 8 | cut -c1-300 | tee -a "$LOG/pipeline.log"; }
st_keep() {
  mkdir -p "$LOG/v0_ileans"
  (cd "$B" && find . -name '*.ilean' -print0 | xargs -0 cp --parents -t "$LOG/v0_ileans") || return 1
  [ "$(find "$LOG/v0_ileans" -name '*.ilean' | wc -l)" -ge 790 ]; }
st_project() {
  rm -rf "$DST"; mkdir -p "$DST/.lake"
  (cd "$SRCPROJ" && tar cf - --exclude=./.lake --exclude=./src .) | (cd "$DST" && tar xf -) || return 1
  cp "$HERE/../grh-record-src/lakefile.toml" "$DST/lakefile.toml"                    # standard options: no profiler flags
  ln -s "$(readlink -f "$SRCPROJ/.lake/packages")" "$DST/.lake/packages"
  cp -a "$LOG/renamed_src" "$DST/src"
  [ "$(find "$DST/src" -name '*.lean' | wc -l)" = "$(find "$SRCPROJ/src" -name '*.lean' | wc -l)" ]; }
st_sync() {   # after a re-run of the rename stage: bring the existing, partly built $DST up to date (Lake rebuilds only the files whose text changed)
  cp -a "$LOG/renamed_src/." "$DST/src/" && diff -rq "$LOG/renamed_src" "$DST/src" > /dev/null; }
st_free() { rm -rf "$SRCPROJ/.lake/build"; df -h "$L" | tail -1 | tee -a "$LOG/pipeline.log"; }

stage v0      st_v0      || { res "the v1 chain did not finish: no v2"; exit 2; }
stage rename  st_rename  || { res "RENAME FAILED (see $LOG/rename.log)"; exit 2; }
stage keep    st_keep    || { res "keeping the v0 ileans FAILED"; exit 2; }
stage project st_project || { res "setting up the v2 project FAILED"; exit 2; }
stage sync    st_sync || { res "SYNC FAILED"; exit 2; }
stage free    st_free
touch "$LOG/final_result.txt" "$LOG/stage_commit.done"           # the working copy is no git repository: skip the commit stage of final_pipeline.sh
"$HERE/warm_cache.sh" > /dev/null 2>&1
PROJ=$DST LOG=$LOG KREC=$KREC COMPACT_LOG_DIR=$HERE/../compact-log/readable-v2 "$HERE/final_pipeline.sh"
say "v2 chain finished (exit $?)"
