#!/bin/bash
# keeps the compacter's comparator-style export of Main (leanexport) as a file: compacter/comparator_solution_export.ndjson
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
G="$(dirname "$0")/guard.sh"
OUT=${LSERNAU:-$HOME/lsernau}/kernel/compacter
T="Quot Quot.mk Quot.lift Quot.ind riemannHypothesis riemannZeta_eq_zero_re LFunction_ne_zero_of_half_lt_re LFunction_eq_zero_re LFunction_eq_zero_re_of_isPrimitive propext Quot.sound Classical.choice Nat.add Nat.sub Nat.mul Nat.pow Nat.gcd Nat.div Nat.mod Nat.beq Nat.ble Nat.land Nat.lor Nat.xor Nat.shiftLeft Nat.shiftRight String.ofList Char.ofNat List eagerReduce Nat String String.mk Char optParam autoParam semiOutParam outParam"
cd ${LSERNAU:-$HOME/lsernau}/grh-lean/grh-compacter || exit 1
echo "== leanexport Main (kept) start $(date -u +%T)"
${LSERNAU:-$HOME/lsernau}/run.sh $G 14500 7200 bash -c "exec env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake env $TC/bin/leanexport Main -- $T > $OUT/comparator_solution_export.ndjson" 2>&1
echo "== end $(date -u +%T)"; ls -la $OUT/comparator_solution_export.ndjson
