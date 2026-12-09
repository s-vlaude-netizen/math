#!/usr/bin/env python3
# Definition-level check: do all nonempty subsets of the given positive integers have pairwise distinct means?
# Exact arithmetic: means compared as reduced fractions (S/m), no floating point.  Usage: python3 -I check_valid.py t1 t2 ... tn
import sys
from math import gcd
t = [int(x) for x in sys.argv[1:]]
n = len(t)
assert all(x > 0 for x in t) and len(set(t)) == n
sums = [0] * (1 << n)
for m in range(1, 1 << n):
    low = (m & -m).bit_length() - 1
    sums[m] = sums[m & (m - 1)] + t[low]
seen = {}
for m in range(1, 1 << n):
    c = bin(m).count("1"); s = sums[m]; g = gcd(s, c)
    key = (s // g, c // g)
    if key in seen:
        print("COLLISION", key, [t[i] for i in range(n) if m >> i & 1], [t[i] for i in range(n) if seen[key] >> i & 1]); sys.exit(1)
    seen[key] = m
print(f"valid: all {len(seen)} nonempty subsets of the {n} integers have distinct means")
