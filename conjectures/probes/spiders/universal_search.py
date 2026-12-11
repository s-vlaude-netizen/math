#!/usr/bin/env python3
"""Held-out search for universal pairs (Conjecture 2): for every 1<=p<=q<=QMAX with q != p+1 test S(p,q,r),
r = 1..RMAX, stopping at the first non-real-rooted one.  (q = p+1 is Theorem 1 and is skipped: those are the
expensive cases.)  One JSON line per pair is appended to OUT as soon as it is finished, so a killed run keeps its data.
usage: universal_search.py QMAX RMAX OUT.jsonl"""
import sys, json
from multiprocessing import Pool
from scan3b import good

def work(pq):
    p, q = pq
    for r in range(1, RMAX + 1):
        if not good(p, q, r): return p, q, r        # first failing r
    return p, q, None

if __name__ == '__main__':
    QMAX, RMAX, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    pairs = [(p, q) for p in range(1, QMAX + 1) for q in range(p, QMAX + 1) if q != p + 1]
    with Pool(4) as pool, open(out, 'a') as f:
        for p, q, r in pool.imap_unordered(work, pairs, chunksize=4):
            f.write(json.dumps({"p": p, "q": q, "rmax": RMAX, "first_fail": r}) + "\n"); f.flush()
