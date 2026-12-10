#!/bin/bash
# usage: warm_cache.sh   -> reads the Mathlib and toolchain files into the page cache with many parallel readers.
# After a container restart the disk delivers about 1.5 MB/s to a single reader (every `import Mathlib` then waits minutes); 96 parallel readers get the
# 7 GB in under a minute.  Harmless when the files are cached already.
L=${LSERNAU:-$HOME/lsernau}
P=$L/grh-lean/grh-compact/.lake/packages
T=$L/.elan/toolchains/leanprover--lean4---v4.35.0
find $P $T/lib -type f \( -name '*.olean' -o -name '*.olean.*' -o -name '*.ir' -o -name '*.ilean' -o -name '*.so' -o -name '*.a' \) -print0 | xargs -0 -P 96 -n 8 cat > /dev/null
