#!/usr/bin/env python3
"""Independent check of A372040 witnesses: python3 -I check_witness.py n K e1 e2 ... en
Verifies: n distinct integers in [1, K] and no nonempty subset of them sums to a perfect square
(all 2^n subset sums are enumerated explicitly, no bit tricks)."""
import sys
from math import isqrt
n, K = int(sys.argv[1]), int(sys.argv[2])
a = [int(x) for x in sys.argv[3:]]
assert len(a) == n and len(set(a)) == n and all(1 <= x <= K for x in a), "not an n-subset of [1,K]"
sums = [0]
for x in a:
    sums += [s + x for s in sums]            # all 2^n subset sums, index = bitmask
bad = [(m, s) for m, s in enumerate(sums) if m and isqrt(s) ** 2 == s]
print("OK: no nonempty subset sums to a square" if not bad else f"VIOLATION: {len(bad)} subsets, e.g. mask {bad[0][0]:b} sums to {bad[0][1]}", "| n =", n, "max =", max(a), "total sum =", sum(a))
sys.exit(1 if bad else 0)
