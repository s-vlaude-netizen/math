#!/usr/bin/env python3
"""ref.py N : reference computation (the program of the OEIS entry, with reduced integer pairs instead of Fraction): sizes |S_n| and max numerator/denominator."""
import sys
from math import gcd
N = int(sys.argv[1])
S = {1: {(1, 1), (2, 1)}}
print(1, 2, 2, 1)
for n in range(2, N + 1):
    T = set()
    for k in range(1, n // 2 + 1):
        for (p1, q1) in S[k]:
            for (p2, q2) in S[n - k]:
                s = p1 * q2 + p2 * q1
                a, b = s, q1 * q2; g = gcd(a, b); T.add((a // g, b // g))
                a, b = p1 * p2, s; g = gcd(a, b); T.add((a // g, b // g))
    S[n] = T
    print(n, len(T), max(p for p, q in T), max(q for p, q in T), flush=True)
