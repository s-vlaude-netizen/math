#!/bin/bash
# waits until the comparator monitor reports the end, then resumes (SIGCONT) the paused compacter build (cgroup leanbuild)
until grep -q 'comparator ended' ${LSERNAU:-$HOME/lsernau}/kernel/logs/comparator_stages.txt; do sleep 5; done
for p in $(cat /sys/fs/cgroup/memory/leanbuild/cgroup.procs); do kill -CONT $p 2>/dev/null; done
echo "build resumed $(date -u +%T)"
