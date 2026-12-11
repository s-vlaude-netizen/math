#!/usr/bin/env python3
"""Statistics of real-rooted spiders (>= 3 legs) by order n: count, max #legs, max multiplicity of a leg length,
and the real-rooted ones with >= 4 legs (written to a file).  usage: spider_stats.py NLO NHI [outfile]"""
import sys
from collections import Counter
from spiders import spider_poly, real_rooted, partitions, fmt
lo, hi = int(sys.argv[1]), int(sys.argv[2]); out = open(sys.argv[3], 'a') if len(sys.argv) > 3 else None
for n in range(lo, hi + 1):
    good = []
    for lam in partitions(n - 1):
        if len(lam) >= 3 and real_rooted(spider_poly(lam)): good.append(lam)
    maxlegs = max((len(g) for g in good), default=0)
    maxmult = max((max(Counter(g).values()) for g in good), default=0)
    by_legs = Counter(len(g) for g in good)
    print(f"n={n}: count={len(good)} max_legs={maxlegs} max_mult={maxmult} by #legs={dict(sorted(by_legs.items()))}", flush=True)
    if out:
        for g in good:
            if len(g) >= 4: out.write(f"{n}\t{fmt(g)}\n")
        out.flush()
