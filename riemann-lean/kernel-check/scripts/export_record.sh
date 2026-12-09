#!/bin/bash
# usage: [KEEP=1] [PROJ=dir] [OUT=dir] [REF=file] export_record.sh
# Like export_compacter_leanexport.sh, but for any built working copy (default: the further compacted grh-compacter tree) and with its own output folder,
# so that the stored hashes of the unchanged grh-compacter are never overwritten.  Exports Challenge and Main with the toolchain's bundled `leanexport`,
# with exactly the target list that `lake comparator` uses, streams each export through sha256sum (no 5 GB file on disk unless KEEP=1), and compares the
# two hashes with the reference file REF (default: the hashes stored for grh-compacter before the notation-level golf).
L=${LSERNAU:-$HOME/lsernau}
TC=$L/.elan/toolchains/leanprover--lean4---v4.35.0
G="$(dirname "$0")/guard.sh"
PROJ=${PROJ:-$L/grh-lean/grh-compacter}
OUT=${OUT:-$L/kernel/record}
REF=${REF:-$L/kernel/compacter/comparator_exports.sha256}
T="Quot Quot.mk Quot.lift Quot.ind riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive propext Quot.sound Classical.choice Nat.add Nat.sub Nat.mul Nat.pow Nat.gcd Nat.div Nat.mod Nat.beq Nat.ble Nat.land Nat.lor Nat.xor Nat.shiftLeft Nat.shiftRight String.ofList Char.ofNat List eagerReduce Nat String String.mk Char optParam autoParam semiOutParam outParam"
cd "$PROJ" || exit 1
mkdir -p "$OUT"
: > "$OUT/comparator_exports.sha256"
for pair in "Challenge comparator_challenge_export.ndjson" "Main comparator_solution_export.ndjson"; do
  set -- $pair
  echo "== leanexport $1 start $(date -u +%T)"
  rm -f "$OUT/$2.sha.tmp"
  if [ -n "$KEEP" ]; then sink="tee $OUT/$2 | sha256sum"; else sink="sha256sum"; fi
  $L/run.sh $G 14500 7200 bash -c "exec env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake env $TC/bin/leanexport $1 -- $T > >($sink > $OUT/$2.sha.tmp)" 2>&1
  for i in $(seq 1 60); do [ -s "$OUT/$2.sha.tmp" ] && break; sleep 1; done
  echo "$(cut -d' ' -f1 "$OUT/$2.sha.tmp")  $2" | tee -a "$OUT/comparator_exports.sha256"
  echo "== leanexport $1 end $(date -u +%T)"
done
echo "== reference hashes ($REF):"
cat "$REF"
if diff -q "$OUT/comparator_exports.sha256" "$REF" >/dev/null; then echo "RESULT: both exports are BYTE-IDENTICAL to the reference"; else echo "RESULT: the exports DIFFER from the reference"; fi
