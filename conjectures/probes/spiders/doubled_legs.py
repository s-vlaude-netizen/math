#!/usr/bin/env python3
"""Spiders with every leg length used twice, lengths k..k+j-1:  S(k,k,k+1,k+1,...,k+j-1,k+j-1).
usage: doubled_legs.py KMAX JMAX"""
import sys, time
from spiders import spider_poly, real_rooted
KMAX, JMAX = int(sys.argv[1]), int(sys.argv[2])
print("rows k, columns j=2..JMAX (2j legs): R real-rooted, . not")
for k in range(1, KMAX + 1):
    row = ''
    for j in range(2, JMAX + 1):
        legs = tuple(l for t in range(k, k + j) for l in (t, t))
        row += 'R' if real_rooted(spider_poly(legs)) else '.'
    print(f"k={k:2d}: {row}", flush=True)
