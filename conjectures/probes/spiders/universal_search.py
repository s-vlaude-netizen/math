#!/usr/bin/env python3
"""Held-out search for universal pairs: for every 1<=p<=q<=QMAX test S(p,q,r), r=1..RMAX, stopping at the first
non-real-rooted one.  Survivors are the candidates for 'S(p,q,r) real-rooted for all r' (Conjecture 2).
usage: universal_search.py QMAX RMAX"""
import sys, json
from multiprocessing import Pool
from scan3b import good

def work(pq):
    p, q = pq
    for r in range(1, RMAX + 1):
        if not good(p, q, r): return p, q, r        # first failing r
    return p, q, None

if __name__ == '__main__':
    QMAX, RMAX = int(sys.argv[1]), int(sys.argv[2])
    pairs = [(p, q) for p in range(1, QMAX + 1) for q in range(p, QMAX + 1)]
    firstfail = {}
    with Pool(4) as pool:
        for p, q, r in pool.imap_unordered(work, pairs, chunksize=8):
            firstfail[(p, q)] = r
    surv = sorted(k for k, v in firstfail.items() if v is None)
    print(f"pairs tested: {len(pairs)} (q<={QMAX}, r<={RMAX}); survivors (real-rooted for all r<=RMAX): {surv}")
    late = sorted((v, k) for k, v in firstfail.items() if v is not None)[-12:]
    print("largest first-failure r among non-survivors:", [(k, v) for v, k in late])
