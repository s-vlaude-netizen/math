#!/usr/bin/env python3
"""(1) check f(b) = #zeros of I(P_b;x) in (-inf,-1]  (exact: count j with cos^2(j pi/(b+2)) <= 1/4 via integers)
   (2) eventual defect delta_inf(a,b): delta(S(a,b,c)) at two large c of both parities (c = C, C+1)."""
import sys, math
from multiprocessing import Pool
sys.path.insert(0, '../probes/spiders')
from spiders import spider_poly, getF
from flint import fmpz_poly
def f(b): return (b + 5) // 6 - (1 if b % 6 == 2 else 0)
def zeros_le_minus1(b):
    # zeros of F_b = -1/(4cos^2(j pi/(b+2))), j=1..floor((b+1)/2);  <= -1  <=>  j/(b+2) >= 1/3  <=>  3j >= b+2
    return sum(1 for j in range(1, (b + 1) // 2 + 1) if 3 * j >= b + 2)
def zeros_le_minus1_flint(b):
    return sum(m for r, m in getF(b).complex_roots() if r.real <= -1 + 1e-30 and r.imag == 0)
ok = all(f(b) == zeros_le_minus1(b) for b in range(1, 2001))
ok2 = all(zeros_le_minus1(b) == zeros_le_minus1_flint(b) for b in range(1, 61))
print("f(b) == #zeros of I(P_b) in (-inf,-1] for b<=2000:", ok, "| integer count == flint count for b<=60:", ok2)
def delta(legs):
    return sum(m for r, m in spider_poly(legs).complex_roots() if r.imag != 0) // 2
C = int(sys.argv[1]) if len(sys.argv) > 1 else 150
def work(ab):
    a, b = ab
    return a, b, delta((a, b, C)), delta((a, b, C + 1))
if __name__ == '__main__':
    pairs = [(a, b) for a in range(1, 7) for b in range(a, 31)]
    res = {}
    with Pool(4) as pool:
        for a, b, d0, d1 in pool.imap_unordered(work, pairs):
            res[(a, b)] = (d0, d1)
    for a in range(1, 7):
        print(f"a={a}: " + ' '.join(f"{res[(a,b)][0]}/{res[(a,b)][1]}" if res[(a,b)][0] != res[(a,b)][1] else f"{res[(a,b)][0]}" for b in range(a, 31)))
