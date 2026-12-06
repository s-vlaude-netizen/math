#!/usr/bin/env python3
"""Independent check of A382382 witnesses: python3 -I check_witness.py x0 x1 ... x_{n-1}
Verifies that the variances (exact Fractions) of all subsets with at least 2 elements are pairwise distinct."""
import sys
from fractions import Fraction
from itertools import combinations
X = sorted(int(v) for v in sys.argv[1:])
assert len(set(X)) == len(X)
seen = {}
for r in range(2, len(X) + 1):
    for Y in combinations(X, r):
        m = Fraction(sum(Y), r)
        var = sum((Fraction(y) - m) ** 2 for y in Y) / r
        if var in seen:
            print("VIOLATION: variance", var, "of", Y, "equals that of", seen[var]); sys.exit(1)
        seen[var] = Y
print(f"OK: n = {len(X)}, min = {min(X)}, max = {max(X)}, range k = {max(X)-min(X)}, {len(seen)} subsets with distinct variances")
