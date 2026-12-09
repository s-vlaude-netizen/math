#!/bin/bash
# usage: layout_variant.sh IN_SRC WORK_DIR      IN_SRC: the src/ folder of a record tree (comments are fine, they are blanked by the challenge's counter)
#
# Re-lays out a tree for the challenge's LINE COUNT (a non-blank line costs ceil(width/100); comments and blank lines are free): tactics joined by `;`, commands packed onto long
# lines, every space that Lean does not need removed, `λ` for `fun`.  The tree's text is not otherwise touched.  The result is WORK_DIR/final.  This is a different
# measure from the record's own (non-whitespace characters and tokens): the variant has the same proof but MORE tokens (parentheses, `;`), and is labelled as a line-score variant.
#
# The layout steps are the published scripts of user8485720/grh-golf-entry (tools/, Apache-2.0; commit 18efe4c), which made the leaderboard's 49,372-line entry:
#   join_tactics.py   line breaks that separate tactics become `;`, open blocks get parentheses; every command is checked against Lean's own parse tree (ParseCmp.lean, nothing is elaborated)
#   pack_commands.py  commands that fit on one line are put next to each other (conservative p1, aggressive p2)
#   parse_check.py    the aggressive pack is compared with IN_SRC command by command; files that differ take the conservative pack
#   squeeze_ws.py     spaces Lean's tokenizer does not need are removed; with --lambda `fun` is written `λ`; each file is parsed again
# They are not copied into this repository: clone them (LAYOUT_TOOLS, default: ../user8485720/grh-golf-entry/tools next to the folder LSERNAU points to).
#
# Afterwards (not done here): build the result, check axioms and kernels as for any record tree (final_pipeline.sh with PROJ pointing at a working copy whose src/ is WORK_DIR/final), and
# count with the challenge's own scripts/count_lines.py.  Memory: three Lean processes read Mathlib; do not run this next to a kernel stage (JOBS=2 halves it).
set -u
IN=$(cd "$1" && pwd) || exit 1
J=$2
L=${LSERNAU:-$HOME/lsernau}
TOOLS=${LAYOUT_TOOLS:-$(dirname "$(readlink -f "$L")")/user8485720/grh-golf-entry/tools}
P=${PROJ:-$L/grh-lean/grh-compacter}
LEAN=${LEAN:-$L/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean}
PK=${PACKAGES:-$P/.lake/packages}
JOBS=${JOBS:-3}
for f in join_tactics.py pack_commands.py parse_check.py squeeze_ws.py ParseCmp.lean; do [ -e "$TOOLS/$f" ] || { echo "missing $TOOLS/$f (set LAYOUT_TOOLS)" >&2; exit 1; }; done
[ -x "$LEAN" ] && [ -d "$PK/mathlib/.lake/build/lib/lean" ] || { echo "no Lean ($LEAN) or no Mathlib build under $PK" >&2; exit 1; }
if pgrep -f 'nanoda_bin|con-ron|con-leche|lean4lean|leanchecker|final_pipeline' > /dev/null; then echo "a kernel stage is running: not starting (memory)" >&2; exit 1; fi
HDR=${HDR:-"-- Re-laid out for the challenge's line count from the record tree (grh-record-src) of this repository, derived from lsernau/grh-lean, compact edition (commit 72fead10), Apache-2.0. Only whitespace, \`;\`, \`( )\`, \`(x : _)\` binders and \`λ\` for \`fun\` differ from that tree. Layout scripts: user8485720/grh-golf-entry (Apache-2.0). See NOTICE."}
rm -rf "$J" && mkdir -p "$J"
say() { echo "== $* ($(date -u +%F\ %T))" | tee -a "$J/layout.log"; }
say "[1] join lines, one command at a time, each checked against the original syntax tree"
python3 -I "$TOOLS/join_tactics.py" "$IN" "$J/joined" --lean "$LEAN" --packages "$PK" --jobs "$JOBS" --work "$J/work" >> "$J/layout.log" 2>&1 || { say "join failed"; exit 1; }
say "[2] pack: conservative (p1) and aggressive (p2)"
python3 -I "$TOOLS/pack_commands.py" "$J/joined" "$J/p1" --join-imports --header "$HDR" >> "$J/layout.log" 2>&1 || { say "pack p1 failed"; exit 1; }
python3 -I "$TOOLS/pack_commands.py" "$J/joined" "$J/p2" --join-imports --append-ambiguous --append-to-imports --header "$HDR" >> "$J/layout.log" 2>&1 || { say "pack p2 failed"; exit 1; }
say "[3] parse check of the aggressive pack against the input"
python3 -I "$TOOLS/parse_check.py" "$IN" "$J/p2" --lean "$LEAN" --packages "$PK" --jobs "$JOBS" --work "$J/chk2" --report "$J/chk2/report.json" --normalised >> "$J/layout.log" 2>&1
python3 -I - "$J" <<'PY' | tee -a "$J/layout.log"
import json, os, shutil, sys
j = sys.argv[1]
rep = json.load(open(os.path.join(j, "chk2", "report.json"), encoding="utf-8"))
diff = set(rep["different"])
shutil.copytree(os.path.join(j, "p2"), os.path.join(j, "packed"))
for rel in diff:
    shutil.copyfile(os.path.join(j, "p1", rel), os.path.join(j, "packed", rel))
print("files taken from the conservative pack:", len(diff))
PY
say "[4] remove the spaces Lean does not need"
python3 -I "$TOOLS/squeeze_ws.py" "$J/packed" "$J/final" --lean "$LEAN" --packages "$PK" --jobs "$JOBS" --work "$J/sq" --lambda >> "$J/layout.log" 2>&1 || { say "squeeze failed"; exit 1; }
say "[5] parse check of the final tree against the input"
python3 -I "$TOOLS/parse_check.py" "$IN" "$J/final" --lean "$LEAN" --packages "$PK" --jobs "$JOBS" --work "$J/chk3" --report "$J/chk3/report.json" --normalised >> "$J/layout.log" 2>&1
rc=$?
say "final parse check exit code: $rc (0 = parse-identical to the input up to the neutral changes)"
CH=${CHALLENGE:-$(dirname "$(readlink -f "$L")")/open-challenges/shortest-riemann-hypothesis-proof}
if [ -f "$CH/scripts/count_lines.py" ]; then
  say "[6] the challenge's own count"
  for T in packed final; do echo "$T: $(python3 -I "$CH/scripts/count_lines.py" "$J/$T" 2>&1 | tail -n 1)" | tee -a "$J/layout.log"; done
fi
say "done"
exit $rc
