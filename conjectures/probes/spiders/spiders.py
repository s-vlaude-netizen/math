#!/usr/bin/env python3
"""Spiders S(l_1,...,l_m) (m>=3 legs of lengths l_i>=1 joined at a centre; n = 1 + sum l_i).
I(S;x) = prod F_{l_i}(x) + x * prod F_{l_i - 1}(x),  F_j = I(P_j;x) (F_0=1, F_1=1+x, F_j = F_{j-1} + x F_{j-2}).
Exact real-rootedness via python-flint (arb vs acb roots)."""
import sys
from collections import Counter
import flint
from flint import fmpz_poly

X = fmpz_poly([0, 1])
F = [fmpz_poly([1]), fmpz_poly([1, 1])]

def getF(j):
    while len(F) <= j: F.append(F[-1] + X * F[-2])
    return F[j]

def spider_poly(legs):
    a = fmpz_poly([1]); b = fmpz_poly([1])
    for l in legs:
        a = a * getF(l); b = b * getF(l - 1)
    return a + X * b

def real_rooted(p):
    return all(r.imag == 0 for r, m in p.complex_roots())   # flint: real roots come back with exactly-zero imaginary part

def partitions(n, maxpart=None):
    if maxpart is None: maxpart = n
    if n == 0: yield (); return
    for k in range(min(n, maxpart), 0, -1):
        for rest in partitions(n - k, k): yield (k,) + rest

def fmt(legs):
    c = Counter(legs)
    return ' '.join(f"{l}^{c[l]}" if c[l] > 1 else f"{l}" for l in sorted(c))

if __name__ == '__main__':
    lo, hi = int(sys.argv[1]), int(sys.argv[2]); show = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    for n in range(lo, hi + 1):
        tot = 0; good = []
        for lam in partitions(n - 1):
            if len(lam) < 3: continue
            tot += 1
            if real_rooted(spider_poly(lam)): good.append(lam)
        print(f"n={n}: spiders(>=3 legs)={tot} real-rooted={len(good)}", flush=True)
        if n <= show:
            for g in good: print("    ", fmt(g))
