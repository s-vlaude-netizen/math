#!/bin/bash
# usage: verify_entry.sh ENTRY_SRC WORK
# Independent check of an entry of the Shortest Riemann Hypothesis Proof challenge with the challenge's own verifier, scripts/verify.py (count, build, export,
# judge), on the local Lean and Mathlib build and without Docker.  ENTRY_SRC is the folder that holds Main.lean.  For an entry pinned to a commit, extract that
# folder first (`git archive COMMIT FOLDER | tar -x -C EMPTYDIR`), so that nothing but the pinned files is looked at.
# The trusted harness (Statements, judge, export-entry) is built from a copy of the challenge's harness/, with the already built Mathlib packages linked in.
# The entry is built, exported and judged inside bubblewrap without network and with only WORK writable (like the CI container); the build is fenced into a
# memory cgroup and niced like build_compacter.sh.  Refuses to start while a kernel-check stage runs: a build and a kernel check do not fit into memory together.
# Resumable: WORK/harness.done.  Outputs: WORK/verify_entry.log (everything), WORK/run/verdict.json (the verifier's verdict), WORK/run/build/build.log,
# WORK/mem.log (time, biggest lean process in MB, all lean processes in MB, their number; every 15 s).
# Env: LSERNAU (default ~/lsernau), CHALLENGE (the challenge's clone; default open-challenges/shortest-riemann-hypothesis-proof next to the folder LSERNAU points
# into), PACKAGES (the built Mathlib packages; default those of the grh-compacter project), BUILD_MEM_GB (10), BUILD_CPUS (0-3), BUILD_TIMEOUT (seconds, 28800;
# the CI limit is 16800).
L=${LSERNAU:-$HOME/lsernau}
CH=${CHALLENGE:-$(dirname "$(readlink -f "$L")")/open-challenges/shortest-riemann-hypothesis-proof}
PK=$(readlink -f "${PACKAGES:-$L/grh-lean/grh-compacter/.lake/packages}")
TC=$L/.elan/toolchains/leanprover--lean4---v4.35.0
SRC=$(readlink -f "${1:?usage: verify_entry.sh ENTRY_SRC WORK}")
W=$(readlink -f -m "${2:?usage: verify_entry.sh ENTRY_SRC WORK}")
MEMGB=${BUILD_MEM_GB:-10}; CPUS=${BUILD_CPUS:-0-3}
mkdir -p "$W/home" "$W/run"; LOG=$W/verify_entry.log
say() { echo "== $* ($(date -u +%F\ %T))" | tee -a "$LOG"; }
[ -f "$SRC/Main.lean" ] || { say "no Main.lean in $SRC"; exit 2; }
[ -d "$CH/harness" ] || { say "no clone of the challenge at $CH"; exit 2; }
[ -d "$PK/mathlib" ] || { say "no built Mathlib in $PK"; exit 2; }
if pgrep -f 'final_pipeline.sh|lake comparator|lean4lean|nanoda_bin|con-ron|con-leche|leanchecker' > /dev/null; then
  say "a kernel-check stage is running: not starting"; exit 3; fi
avail=$(df --output=avail -BG "$W" | tail -1 | tr -dc 0-9)
[ "${avail:-0}" -ge 8 ] || { say "only ${avail:-?} GB of disk free; the build needs about 8"; exit 4; }
say "start: entry $SRC; challenge clone $(git -C "$CH" rev-parse --short HEAD 2>/dev/null); Mathlib packages $PK"
say "entry files $(find "$SRC" -type f | wc -l), identity $(cd "$SRC" && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-16)"
RUN="$L/run.sh env PATH=$TC/bin:/usr/local/bin:/usr/bin:/bin"

# 1. the trusted harness
if [ ! -e "$W/harness.done" ]; then
  say "harness: copy and build"
  rm -rf "$W/challenge"; mkdir -p "$W/challenge/harness/.lake"
  cp -r "$CH/scripts" "$W/challenge/scripts"; rm -rf "$W/challenge/scripts/__pycache__"
  (cd "$CH/harness" && tar --exclude=.lake -cf - .) | tar -xf - -C "$W/challenge/harness"
  ln -s "$PK" "$W/challenge/harness/.lake/packages"
  (cd "$W/challenge/harness" && $RUN lake build Statements judge export-entry) >> "$LOG" 2>&1 || { say "harness build FAILED"; exit 1; }
  touch "$W/harness.done"
fi

# 2. build, export, judge: no network, only WORK writable
BW=()
if command -v bwrap > /dev/null; then
  T=(bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --bind "$W" "$W" --ro-bind "$SRC" "$SRC" --die-with-parent)
  if "${T[@]}" --unshare-net true 2> /dev/null; then BW=("${T[@]}" --unshare-net); say "sandbox: bubblewrap, no network, only $W writable"
  elif "${T[@]}" true 2> /dev/null; then BW=("${T[@]}"); say "sandbox: bubblewrap, only $W writable (network not cut off)"; fi
fi
[ ${#BW[@]} -gt 0 ] || say "sandbox: none (bubblewrap does not run here)"
CG=/sys/fs/cgroup/memory/leanbuild
if [ -d /sys/fs/cgroup/memory ] && mkdir -p $CG && echo $((MEMGB*1024*1024*1024)) > $CG/memory.limit_in_bytes && echo $$ > $CG/cgroup.procs; then
  echo 500 > /proc/$$/oom_score_adj; say "memory cgroup: $MEMGB GiB"; else say "memory cgroup: none"; fi
( while :; do printf '%s ' "$(date -u +%H:%M:%S)" >> "$W/mem.log"
    ps -eo rss=,comm= | awk '$2=="lean"{s+=$1; if($1>m)m=$1; n++} END{printf "%d %d %d\n", m/1024, s/1024, n}' >> "$W/mem.log"; sleep 15; done ) &
SAMP=$!; trap 'kill $SAMP 2> /dev/null' EXIT
say "verify.py start (cpus $CPUS)"
SECONDS=0
taskset -c "$CPUS" nice -n 10 "${BW[@]}" $RUN HOME="$W/home" RHGOLF_BUILD_TIMEOUT="${BUILD_TIMEOUT:-28800}" \
  python3 -I "$W/challenge/scripts/verify.py" --src "$SRC" --skip-harness --work "$W/run" >> "$LOG" 2>&1
rc=$?
say "verify.py exit code $rc after $((SECONDS/60)) min"

# 3. summary
python3 -I - "$W" <<'EOF' 2>&1 | tee -a "$LOG"
import json, os, re, sys
w = sys.argv[1]
try:
    v = json.load(open(os.path.join(w, 'run', 'verdict.json')))
except Exception as e:
    print('SUMMARY: no verdict.json:', e); sys.exit(0)
j = v.get('judge') or {}
print('SUMMARY: ok=%s stage=%s score=%s tracks=%s' % (v.get('ok'), v.get('stage'), v.get('score'), v.get('tracks')))
print('SUMMARY: build %s min (CI limit 280), judge %s min, replayed constants %s, replay seconds %s, error %s' % (
    v.get('build_minutes'), v.get('judge_minutes'), j.get('replayed_constants'), j.get('replay_seconds'), v.get('error') or j.get('error')))
print('SUMMARY: count %s, flags %s' % (v.get('count'), v.get('flags')))
for n, t in sorted((j.get('theorems') or {}).items()):
    print('SUMMARY: theorem %s: proved=%s axioms=%s %s' % (n, t.get('proved'), t.get('axioms'), t.get('reason') or ''))
pk = pk2 = 0
try:
    for line in open(os.path.join(w, 'mem.log')):
        f = line.split()
        if len(f) == 4: pk, pk2 = max(pk, int(f[1])), max(pk2, int(f[2]))
except OSError:
    pass
print('SUMMARY: peak memory: biggest lean process %d MB, all lean processes together %d MB' % (pk, pk2))
try:
    times = []
    for line in open(os.path.join(w, 'run', 'build', 'build.log'), errors='replace'):
        m = re.search(r'Built (\S+) \((\d+(?:\.\d+)?)(ms|s|m)', line)
        if m: times.append((float(m.group(2)) * {'ms': 0.001, 's': 1, 'm': 60}[m.group(3)], m.group(1)))
    times.sort(reverse=True)
    print('SUMMARY: slowest modules (s):', ', '.join('%s %.0f' % (n, t) for t, n in times[:8]))
except OSError:
    pass
EOF
exit $rc
