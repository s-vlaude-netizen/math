#!/bin/bash
# usage: [KEEP=1] export_compacter_leanexport.sh   (after build_compacter.sh and `lake build Challenge` succeeded in grh-compacter)
# Exports Challenge and Main of the compacted project with the toolchain's bundled `leanexport`, with exactly the target list that
# `lake comparator` uses (5 theorems, 3 axioms, Quot*, the 26 kernel primitives), streams each export through sha256sum (no 5 GB file
# on disk unless KEEP=1) and prints the hashes next to those of the unchanged grh-compact (exportcmp/comparator_exports.sha256).
TC=/home/user/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0
G=/tmp/claude-0/-home-user/d2b279bd-d4f4-5072-be7f-ccaf61d9a5f6/scratchpad/lean/guard.sh
OUT=/home/user/lsernau/kernel/compacter
T="Quot Quot.mk Quot.lift Quot.ind riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive propext Quot.sound Classical.choice Nat.add Nat.sub Nat.mul Nat.pow Nat.gcd Nat.div Nat.mod Nat.beq Nat.ble Nat.land Nat.lor Nat.xor Nat.shiftLeft Nat.shiftRight String.ofList Char.ofNat List eagerReduce Nat String String.mk Char optParam autoParam semiOutParam outParam"
cd /home/user/lsernau/grh-lean/grh-compacter || exit 1
mkdir -p $OUT
: > $OUT/comparator_exports.sha256
for pair in "Challenge comparator_challenge_export.ndjson" "Main comparator_solution_export.ndjson"; do
  set -- $pair
  echo "== leanexport $1 start $(date -u +%T)"
  rm -f $OUT/$2.sha.tmp
  if [ -n "$KEEP" ]; then sink="tee $OUT/$2 | sha256sum"; else sink="sha256sum"; fi
  /home/user/lsernau/run.sh $G 14500 7200 bash -c "exec env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake env $TC/bin/leanexport $1 -- $T > >($sink > $OUT/$2.sha.tmp)" 2>&1
  for i in $(seq 1 60); do [ -s $OUT/$2.sha.tmp ] && break; sleep 1; done
  echo "$(cut -d' ' -f1 $OUT/$2.sha.tmp)  $2" | tee -a $OUT/comparator_exports.sha256
  echo "== leanexport $1 end $(date -u +%T)"
done
echo "== sha256 of the unchanged grh-compact's exports (exportcmp/comparator_exports.sha256):"
cat /home/user/lsernau/kernel/exportcmp/comparator_exports.sha256
if diff -q $OUT/comparator_exports.sha256 /home/user/lsernau/kernel/exportcmp/comparator_exports.sha256 >/dev/null; then echo "RESULT: both comparator exports of the compacter are BYTE-IDENTICAL to those of the original"; else echo "RESULT: the exports DIFFER"; fi
