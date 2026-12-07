#!/bin/bash
# usage: verify_compacter.sh   (after build_compacter.sh succeeded): axioms of the five theorems in the compacted project
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
cd ${LSERNAU:-$HOME/lsernau}/grh-lean/grh-compacter || exit 1
echo "== axioms $(date -u +%T)"
time ${LSERNAU:-$HOME/lsernau}/run.sh env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin $TC/bin/lake env lean scripts/PrintAxioms.lean 2>&1
echo "== axioms end $(date -u +%T)"
