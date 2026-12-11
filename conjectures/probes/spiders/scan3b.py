#!/usr/bin/env python3
"""Exact scan of 3-leg spiders S(a,b,c), a<=b<=c.  Appends one JSON line per (a,b) to OUT as soon as it is done
(so a killed run still leaves data).  Real-rootedness: Newton-inequality screen (necessary, exact integers)
followed by certified root isolation (python-flint / Arb): all roots have exactly-zero imaginary part.
usage: scan3b.py AMAX CMAX OUT.jsonl"""
import sys, json
from multiprocessing import Pool
from spiders import spider_poly, real_rooted

def newton_ok(c):
    d = len(c) - 1
    for k in range(1, d):
        if c[k] * c[k] * k * (d - k) < c[k - 1] * c[k + 1] * (k + 1) * (d - k + 1):
            return False
    return True

def good(a, b, c):
    p = spider_poly((a, b, c))
    co = [int(t) for t in p.coeffs()]
    return newton_ok(co) and real_rooted(p)

def work(ab):
    a, b = ab
    return a, b, [c for c in range(b, CMAX + 1) if good(a, b, c)]

if __name__ == '__main__':
    AMAX = int(sys.argv[1]); CMAX = int(sys.argv[2]); out = sys.argv[3]
    pairs = [(a, b) for a in range(1, AMAX + 1) for b in range(a, AMAX + 1)]
    pairs.sort(key=lambda t: t[1])      # small jobs first: partial results are useful early
    with Pool(4) as pool, open(out, 'a') as f:
        for a, b, cs in pool.imap_unordered(work, pairs, chunksize=1):
            f.write(json.dumps({"a": a, "b": b, "cmax": CMAX, "good_c": cs}) + "\n"); f.flush()
