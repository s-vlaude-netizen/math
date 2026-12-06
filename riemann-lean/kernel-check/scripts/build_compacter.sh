#!/bin/bash
# usage: build_compacter.sh   -> builds the default targets of /home/user/lsernau/grh-lean/grh-compacter in the clean environment
# (same command as the authors' `lake build`).  The Mathlib packages are reached through the symlink .lake/packages (built once, not rebuilt).
# The build is fenced into a memory cgroup (8 GiB) and made the preferred OOM victim, so that it cannot starve checkers running at the same time; niced.
TC=/home/user/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0
CG=/sys/fs/cgroup/memory/leanbuild
mkdir -p $CG && echo $((8*1024*1024*1024)) > $CG/memory.limit_in_bytes && echo $$ > $CG/cgroup.procs
echo 500 > /proc/$$/oom_score_adj
cd /home/user/lsernau/grh-lean/grh-compacter || exit 1
echo "== build start $(date -u +%T)  (cgroup limit $(cat $CG/memory.limit_in_bytes))"
time /home/user/lsernau/run.sh env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin nice -n 10 $TC/bin/lake build 2>&1
rc=${PIPESTATUS[0]}
echo "== build end $(date -u +%T) lake exit code $rc  (cgroup peak usage $(cat $CG/memory.max_usage_in_bytes) bytes, failcnt $(cat $CG/memory.failcnt))"
