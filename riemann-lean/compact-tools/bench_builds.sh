#!/bin/bash
# bench_builds.sh EDITION_DIR WORKDIR [LAKEFILE...]
# Builds a published edition from scratch, once per lakefile (default: lakefile.fast.toml, then lakefile.toml), in a fresh copy of its src, lakefile, manifest and toolchain under WORKDIR,
# and writes the wall time of each build and a hash list of its .olean files to WORKDIR. If the two hash lists are equal, the quick build makes the same artifacts as the normal one.
# Resumable: a finished build leaves WORKDIR/done.<lakefile>. The build of the last lakefile is kept, the others are deleted after their hash list is made.
# Needs the Mathlib packages of ~/lsernau/grh-lean/grh-compact (shared by symlink) and about 8 GB of free disk. Run it alone on the machine, with setsid nohup.
set -u
E=$(readlink -f "$1"); W=$(mkdir -p "$2" && readlink -f "$2"); shift 2
LFS=("$@"); [ ${#LFS[@]} = 0 ] && LFS=(lakefile.fast.toml lakefile.toml)
export PATH=~/lsernau/.elan/toolchains/leanprover--lean4---v4.35.0/bin:$PATH
HERE=$(cd "$(dirname "$0")" && pwd)
PKG=$(readlink -f ~/lsernau/grh-lean/grh-compact/.lake/packages)
P=$W/project; n=${#LFS[@]}; i=0
for LF in "${LFS[@]}"; do
  i=$((i+1)); [ -e "$W/done.$LF" ] && continue
  rm -rf "$P"; mkdir -p "$P/.lake"
  cp -r "$E/src" "$P/src" && cp "$E/lean-toolchain" "$E/lake-manifest.json" "$E/$LF" "$P/" || exit 2
  ln -s "$PKG" "$P/.lake/packages"
  bash "$HERE/warm_cache.sh" > /dev/null 2>&1
  s=$(date +%s); (cd "$P" && lake -f "$LF" build > "$W/$LF.build.log" 2>&1); rc=$?; e=$(date +%s)
  printf '%s: lake exit %d, %d min %d s wall, %s modules built, finished %s\n' "$LF" $rc $(( (e-s)/60 )) $(( (e-s)%60 )) "$(grep -c 'Built ' "$W/$LF.build.log")" "$(date -u +%FT%TZ)" >> "$W/result.txt"
  [ $rc = 0 ] || exit 1
  (cd "$P/.lake/build/lib/lean" && find . -name '*.olean' | sort | xargs sha256sum) > "$W/oleans.$LF.sha256"
  touch "$W/done.$LF"
  [ $i -lt $n ] && rm -rf "$P/.lake/build"
done
if [ $n = 2 ] && [ -e "$W/oleans.${LFS[0]}.sha256" ] && [ -e "$W/oleans.${LFS[1]}.sha256" ]; then
  if cmp -s "$W/oleans.${LFS[0]}.sha256" "$W/oleans.${LFS[1]}.sha256"; then echo "olean files of the two builds: identical ($(wc -l < "$W/oleans.${LFS[0]}.sha256") files)" >> "$W/result.txt"
  else echo "olean files of the two builds: $(diff "$W/oleans.${LFS[0]}.sha256" "$W/oleans.${LFS[1]}.sha256" | grep -c '^<') differ" >> "$W/result.txt"; fi
fi
echo "bench_builds finished $(date -u +%FT%TZ)" >> "$W/result.txt"
