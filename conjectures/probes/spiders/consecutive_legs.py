#!/usr/bin/env python3
"""Test spiders whose legs are m consecutive lengths k, k+1, ..., k+m-1 (and variants).
usage: consecutive_legs.py KMAX MMAX"""
import sys, time
from spiders import spider_poly, real_rooted
KMAX, MMAX = int(sys.argv[1]), int(sys.argv[2])
t0 = time.time()
print("rows k=1..KMAX, columns m=3..MMAX: R = real-rooted, . = not")
for k in range(1, KMAX + 1):
    row = ''.join('R' if real_rooted(spider_poly(tuple(range(k, k + m)))) else '.' for m in range(3, MMAX + 1))
    print(f"k={k:2d}: {row}", flush=True)
print("time", round(time.time() - t0, 1), "s")
