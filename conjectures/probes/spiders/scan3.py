#!/usr/bin/env python3
"""Exact scan of 3-leg spiders S(a,b,c), a<=b<=c.  Output JSON {"a,b": [good c ...]} (c from b..CMAX)."""
import sys, json
from multiprocessing import Pool
from spiders import spider_poly, real_rooted
AMAX = int(sys.argv[1]); CMAX = int(sys.argv[2]); out = sys.argv[3]

def work(ab):
    a, b = ab
    return (a, b), [c for c in range(b, CMAX + 1) if real_rooted(spider_poly((a, b, c)))]

if __name__ == '__main__':
    pairs = [(a, b) for a in range(1, AMAX + 1) for b in range(a, AMAX + 1)]
    # biggest jobs first for load balance
    pairs.sort(key=lambda t: -(CMAX - t[1]))
    res = {}
    with Pool(4) as pool:
        for k, (ab, cs) in enumerate(pool.imap_unordered(work, pairs, chunksize=2)):
            res[f"{ab[0]},{ab[1]}"] = cs
            if k % 50 == 0: print(k, len(pairs), flush=True)
    json.dump(res, open(out, 'w'))
    print("done", len(res))
