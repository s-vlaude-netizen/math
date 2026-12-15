#!/bin/bash
# STATUS: written and syntax-checked, never run to completion here (this machine has too little disk for a 2,500-module closure); meant for a machine with >= 40 GB free.
# alpoge_build.sh - build ONE Alpoge project target from unpacked MIT tarballs, in the clean sandbox, with a memory fence and a disk guard.
# usage: alpoge_build.sh RUNNER BUILD_DIR PROJECT TARGET UNPACK_DIR [UNPACK_DIR ...]
#   RUNNER      clean-environment wrapper (no tokens or keys, own HOME and ELAN_HOME), e.g. ~/lsernau/run.sh
#   BUILD_DIR   fresh directory; the project is COPIED there (the downloaded files are never built in place)
#   PROJECT     e.g. project-11;  TARGET e.g. Statements.AbcInequalityRationalsProved  (built as a module target)
#   UNPACK_DIR  directories that contain Arithmetic/PROJECT (project files are spread over several tarballs)
# Environment: BUILD_MEM_GB (default 9), BUILD_CPUS (default 0-3), MIN_FREE_GB (default 1.5: the build is stopped, resumable, below this).
# Needs about 7 GB for the Mathlib packages plus the build output; check `df` first.  Resumable: run it again.
RUN=$1; BD=$2; PROJ=$3; TARGET=$4; shift 4
MEMGB=${BUILD_MEM_GB:-9}; CPUS=${BUILD_CPUS:-0-3}; MINKB=$(python3 -c "print(int(float('${MIN_FREE_GB:-1.5}')*1048576))")
log() { echo "[$(date -u '+%F %T')] $*"; }
mkdir -p "$BD" && cd "$BD" || exit 1
if [ ! -f .copied ]; then
  for U in "$@"; do [ -d "$U/Arithmetic/$PROJ" ] && cp -an "$U/Arithmetic/$PROJ/." "$BD/"; done
  touch .copied
fi
log "lean files: $(find src -name '*.lean' | wc -l); toolchain: $(cat lean-toolchain); free: $(df -h . | awk 'NR==2{print $4}')"
log "toolchain and dependency check"; "$RUN" bash -c "cd '$BD' && lake --version" 2>&1 | tail -3
if [ ! -f .cache.done ]; then
  log "lake exe cache get (downloads the prebuilt Mathlib)"
  "$RUN" bash -c "cd '$BD' && lake exe cache get" 2>&1 | tail -n 15
  rc=${PIPESTATUS[0]}; log "cache get exit $rc; free: $(df -h . | awk 'NR==2{print $4}')"
  [ "$rc" = 0 ] || { echo "FAILED cache get" > STATUS; exit 2; }
  touch .cache.done
fi
CGH=$("$RUN" bash -c 'echo $HOME'); [ -d "$CGH/.cache/mathlib" ] && { log "mathlib cache archives: $(du -sh "$CGH/.cache/mathlib" | cut -f1) (removed to save disk)"; rm -rf "$CGH/.cache/mathlib"; }
log "packages: $(du -sh .lake/packages 2>/dev/null | cut -f1); free: $(df -h . | awk 'NR==2{print $4}')"
CG=/sys/fs/cgroup/memory/leanbuild
mkdir -p $CG 2>/dev/null && echo $((MEMGB*1073741824)) > $CG/memory.limit_in_bytes 2>/dev/null && echo $$ > $CG/cgroup.procs 2>/dev/null
echo 500 > /proc/$$/oom_score_adj 2>/dev/null
echo "BUILDING" > STATUS; log "build +$TARGET (memory fence ${MEMGB} GiB, cpus $CPUS)"
( "$RUN" bash -c "cd '$BD' && taskset -c $CPUS nice -n 10 lake build +$TARGET" > build.log 2>&1; echo "lake exit $?" >> build.log ) &
BP=$!
while kill -0 $BP 2>/dev/null; do
  sleep 120
  FREE=$(df --output=avail -k . | tail -1)
  N=$(grep -c '^✔ \[' build.log 2>/dev/null); SZ=$(du -sk .lake/build 2>/dev/null | cut -f1)
  log "progress: $(tail -n 1 build.log | cut -c1-90) | built lines: $N | build dir ${SZ:-0} KB | free ${FREE} KB"
  if [ "$FREE" -lt "$MINKB" ]; then
    pkill -TERM -f "lake build +$TARGET"; sleep 20; echo "STOPPED_LOW_DISK" > STATUS; log "stopped: free space below limit; resumable"; break
  fi
done
wait $BP 2>/dev/null
tail -n 3 build.log | cut -c1-200
grep -q '^lake exit 0' build.log && echo "BUILD_OK" > STATUS
log "status: $(cat STATUS)"
