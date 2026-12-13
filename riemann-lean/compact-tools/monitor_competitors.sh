#!/bin/bash
# monitor_competitors.sh: reports what changed since the last run in the cloned third-party repositories (head of the remote), in the pull requests of the challenge
# repository, and among new repositories named grh-lean* (created in the last 3 days). The state is kept in ~/.monitor_state; the first run only creates it.
# One line per change, then a summary line. Nothing is cloned or pulled. Needs git and gh.
HERE=$(cd "$(dirname "$0")" && pwd); R=$(cd "$HERE/../../.." && pwd)     # the folder that holds the clones next to the repository this script is in
S=~/.monitor_state; [ -e "$S" ] && FIRST=0 || FIRST=1
declare -A old new
[ $FIRST = 0 ] && while read -r k v; do old[$k]=$v; done < "$S"
for d in "$R"/extra-clones/*/ "$R"/ellazhangca/*/ "$R"/user8485720/*/ "$R"/open-challenges/*/ "$R"/lsernau/grh-lean/; do
  [ -d "$d/.git" ] || continue
  u=$(git -C "$d" remote get-url origin | sed 's#//[^@/]*@#//#; s#^https://github.com/##; s#\.git$##')
  new[head:$u]=$(timeout 60 git -C "$d" ls-remote origin HEAD 2>/dev/null | cut -f1 | head -1)
done
ch=$R/open-challenges/shortest-riemann-hypothesis-proof
[ -d $ch/.git ] && while read -r h r; do new[pr:${r#refs/pull/}]=$h; done < <(timeout 60 git -C $ch ls-remote origin 'refs/pull/*/head' 2>/dev/null)
while read -r r; do new[repo:$r]=1; done < <(timeout 60 gh api -X GET search/repositories -f q="grh-lean in:name created:>=$(date -u -d '3 days ago' +%F)" -f per_page=30 --jq '.items[].full_name' 2>/dev/null)
n=0
if [ $FIRST = 0 ]; then
  for k in "${!new[@]}"; do
    if [ "${old[$k]:-}" != "${new[$k]}" ]; then n=$((n+1)); echo "CHANGED $k: ${old[$k]:0:7} -> ${new[$k]:0:7}"; fi
  done
fi
: > "$S"; for k in "${!new[@]}"; do echo "$k ${new[$k]}" >> "$S"; done
[ $FIRST = 1 ] && echo "state created: ${#new[@]} entries" || echo "monitor: $n change(s) among ${#new[@]} entries"
