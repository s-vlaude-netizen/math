#!/bin/bash
# setup_lean.sh: re-creates the Lean 4 installation that erdos609/lean/ uses (see README.md in this directory), e.g. on a fresh machine.
#
# usage:  bash setup_lean.sh [PREFIX]          PREFIX = absolute path, default /home/user
#         SKIP_MATHLIB=1 bash setup_lean.sh    only the toolchain (947 MB download, 3.3 GB on disk, about 1 minute)
#
# Result:  PREFIX/lean-4.36.0-linux               the official Lean 4.36.0 release (lean, lake, leanc), from releases.lean-lang.org
#          PREFIX/leanprover-community/mathlib4   Mathlib at the tag v4.36.0 with its prebuilt cache (7.3 GB, about 5 minutes)
#          PREFIX/lean-tools/lratcheck            the checker built from LratCheck.lean (10 seconds)
# Idempotent: every step is skipped when its result is already there.  Needs about 11 GB of free disk space and network access to
# releases.lean-lang.org, github.com (git clone) and the Mathlib cache (what `lake exe cache get` uses).
# It runs no installer script from the network, does not touch ~/.elan or any other Lean installation, and checks the zip against the
# SHA-256 of the file that was used on 2026-12-04 (trust on first use; the zip is the one published for v4.36.0).
# Every step below was run by hand in the session of 2026-12-04 before it was put into this script.

PREFIX=${1:-/home/user}
VER=4.36.0
ZIP_SHA256=92a996be487b48e1c2f2985be6b150490475c94d02f5a5e26665a9dab780902a
LEAN=$PREFIX/lean-$VER-linux
MATHLIB=$PREFIX/leanprover-community/mathlib4
TOOLS=$PREFIX/lean-tools
HERE=$(cd "$(dirname "$0")" && pwd)
fail() { echo "setup_lean: $*" >&2; exit 1; }
case "$PREFIX" in /*) ;; *) fail "PREFIX must be an absolute path (git clone below must not run relative to a working directory)";; esac
mkdir -p "$PREFIX" || fail "cannot create $PREFIX"

# 1. the toolchain
if [ -x "$LEAN/bin/lean" ]; then
  echo "toolchain present: $("$LEAN/bin/lean" --version | head -1)"
else
  command -v unzip >/dev/null || fail "unzip is needed"
  T=$(mktemp -d "$PREFIX/.lean-dl.XXXXXX") || fail "cannot create a temporary directory in $PREFIX"
  curl -fsS -L -o "$T/lean.zip" "https://releases.lean-lang.org/lean4/v$VER/lean-$VER-linux.zip" || { rm -rf "$T"; fail "download of the toolchain failed"; }
  [ "$(sha256sum "$T/lean.zip" | cut -d' ' -f1)" = "$ZIP_SHA256" ] || { rm -rf "$T"; fail "SHA-256 of the downloaded zip differs from the recorded one (edit ZIP_SHA256 after checking the release)"; }
  ( cd "$PREFIX" && unzip -q "$T/lean.zip" ) || { rm -rf "$T"; fail "unzip failed"; }
  rm -rf "$T"
  [ -x "$LEAN/bin/lean" ] || fail "no $LEAN/bin/lean after unzip"
  echo "toolchain installed: $("$LEAN/bin/lean" --version | head -1)"
fi

# 2. the checker program (needs only the toolchain)
if [ -x "$TOOLS/lratcheck" ]; then
  echo "lratcheck present: $TOOLS/lratcheck"
else
  mkdir -p "$TOOLS" || fail "cannot create $TOOLS"
  W=$(mktemp -d "$PREFIX/.lean-build.XXXXXX") || fail "cannot create a temporary directory"
  cp "$HERE/LratCheck.lean" "$W/" && ( cd "$W" && "$LEAN/bin/lean" -c LratCheck.c LratCheck.lean && "$LEAN/bin/leanc" -O3 -o "$TOOLS/lratcheck" LratCheck.c ) || { rm -rf "$W"; fail "building lratcheck failed"; }
  rm -rf "$W"
  echo "lratcheck built: $TOOLS/lratcheck"
fi
# smoke test: the formula {x}, {not x} and its one-step LRAT proof (clause 3 = the empty clause, hints 1 and 2)
S=$(mktemp -d "$PREFIX/.lean-smoke.XXXXXX") && printf 'p cnf 1 2\n1 0\n-1 0\n' > "$S/t.cnf" && printf '3 0 1 2 0\n' > "$S/t.lrat"
"$TOOLS/lratcheck" "$S/t.cnf" "$S/t.lrat" | grep -q VERIFIED || { rm -rf "$S"; fail "smoke test of lratcheck failed"; }
rm -rf "$S"; echo "smoke test of lratcheck: VERIFIED"

# 3. Mathlib (only needed for Statement.lean)
if [ "${SKIP_MATHLIB:-0}" = 1 ]; then echo "Mathlib skipped (SKIP_MATHLIB=1)"; exit 0; fi
if [ -f "$MATHLIB/lean-toolchain" ]; then
  echo "Mathlib checkout present: $(git -C "$MATHLIB" describe --tags 2>/dev/null)"
else
  mkdir -p "$PREFIX/leanprover-community" || fail "cannot create $PREFIX/leanprover-community"
  # run from / with absolute paths: git tries the address as a path first, so a stray entry named `https:` in a working directory could be cloned instead
  ( cd / && GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --branch "v$VER" https://github.com/leanprover-community/mathlib4 "$MATHLIB" ) || fail "git clone of Mathlib failed"
fi
[ "$(cat "$MATHLIB/lean-toolchain")" = "leanprover/lean4:v$VER" ] || fail "the Mathlib checkout wants $(cat "$MATHLIB/lean-toolchain"), not v$VER"
if [ -f "$MATHLIB/.lake/build/lib/lean/Mathlib.olean" ]; then
  echo "Mathlib cache present"
else
  ( cd "$MATHLIB" && PATH="$LEAN/bin:$PATH" GIT_LFS_SKIP_SMUDGE=1 lake exe cache get ) || fail "lake exe cache get failed"
fi
# smoke test: Statement.lean compiles; its two target theorems are `sorry` on purpose, so exactly two such warnings are expected
OUT=$(cd "$MATHLIB" && PATH="$LEAN/bin:$PATH" lake env lean "$HERE/Statement.lean" 2>&1)
echo "$OUT" | grep -q "error" && { echo "$OUT" | head -5; fail "Statement.lean does not compile"; }
echo "smoke test of Mathlib: Statement.lean compiles ($(echo "$OUT" | grep -c 'declaration uses `sorry`') sorry warnings, 2 expected)"
echo "done: PATH=$LEAN/bin:\$PATH ; lratcheck: $TOOLS/lratcheck"
