#!/bin/bash
# Sanity (mutation) test of the checkers.  Three small exports (made with the bundled leanexport from `Init`):
#   small_ok          valid
#   small_bad_thm     = small_ok + `theorem bogus : False := True.intro`        (ill-typed: must be REJECTED)
#   small_bad_axiom   = small_ok + `axiom bogus : False`                        (type-correct, but not a permitted axiom)
# For each checker the real exit code and the tail of its output are printed.
TC=${LSERNAU:-$HOME/lsernau}/.elan/toolchains/leanprover--lean4---v4.35.0
D=${LSERNAU:-$HOME/lsernau}/kernel/sanity
run() { # label cmd...
  local label="$1"; shift
  local out rc
  out=$(timeout 300 "$@" 2>&1); rc=$?
  printf '%-28s exit %3d  %s\n' "$label" "$rc" "$(printf '%s' "$out" | grep -v '^\s*$' | tail -2 | tr '\n' ' ' | cut -c1-170)"
}
for f in small_ok small_bad_thm small_bad_axiom; do
  echo "=== $f"
  cat > $D/$f.nanoda.json <<EOT
{"export_file_path":"$D/$f.ndjson","use_stdin":false,"num_threads":1,"permitted_axioms":["propext","Classical.choice","Quot.sound"],"unpermitted_axiom_hard_error":true,"nat_extension":true,"string_extension":true,"print_success_message":true}
EOT
  run "nanoda 0.4.33 (built here)" $HOME/ammkrn/nanoda_lib/target/release/nanoda_bin $D/$f.nanoda.json
  run "nanoda 0.4.19 (bundled)"    $TC/bin/nanoda_bin $D/$f.nanoda.json
  run "con-ron --verified"         $TC/bin/con-ron --jobs=1 $D/$f.ndjson
  run "con-leche --verified"       $TC/bin/con-leche --jobs=1 $D/$f.ndjson
  run "leanchecker --from-export"  $TC/bin/leanchecker --from-export $D/$f.ndjson
  run "leanchecker-paranoid"       $TC/bin/leanchecker-paranoid --from-export $D/$f.ndjson
  run "lean4lean --import"         $TC/bin/lean4lean --import $D/$f.ndjson
done
