#!/usr/bin/env python3
"""RH-defect delta(S(a,b,c)) = #non-real zero pairs of I(S(a,b,c);x) for 3-leg spiders.
usage: defect_spiders.py AMAX BMAX CMAX  -> table of max_c delta for each (a,b), and the c-profile for a few pairs"""
import sys
sys.path.insert(0, '../probes/spiders')
from spiders import spider_poly
def delta(legs):
    return sum(m for r, m in spider_poly(legs).complex_roots() if r.imag != 0) // 2
A, B, C = map(int, sys.argv[1:4])
print("max over c in [b, C] of delta(S(a,b,c));  rows a, columns b = a..B")
for a in range(1, A + 1):
    row = []
    for b in range(a, B + 1):
        ds = [delta((a, b, c)) for c in range(b, C + 1)]
        row.append(max(ds))
    print(f"a={a:2d}: " + ' '.join(f"{v}" for v in row))
