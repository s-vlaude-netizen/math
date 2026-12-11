#!/usr/bin/env python3
"""Held-out test of the Opus 5.5 Hypothesis for 3-leg spiders.
For every a<=b in the given range and every c in [b, CMAX(b)] compute the exact defect delta(S(a,b,c)) (flint/Arb) and check
  (U)  delta(S(a,b,c)) <= beta(a,b)                         [upper bound]
  (M)  delta(S(a,b,c)) <= min(beta(a,b), beta(a,c), beta(b,c))  [bound w.r.t. every pair of legs]
  (S)  max_c delta(S(a,b,c)) == beta(a,b)                   [sharpness in the tested c-range]
One JSON line per pair (a,b).   usage: verify_beta.py AMAX BMIN BMAX CMULT CADD OUT.jsonl   (c up to CMULT*b+CADD)"""
import sys, json
from multiprocessing import Pool
sys.path.insert(0, '../probes/spiders')
from spiders import spider_poly
from beta import beta
def delta(legs):
    return sum(m for r, m in spider_poly(legs).complex_roots() if r.imag != 0) // 2
def work(ab):
    a, b = ab
    B = beta(a, b); cmax = CMULT * b + CADD
    ds = {c: delta((a, b, c)) for c in range(b, cmax + 1)}
    viol_U = [c for c, d in ds.items() if d > B]
    viol_M = [c for c, d in ds.items() if d > min(B, beta(a, c), beta(b, c))]
    return {"a": a, "b": b, "beta": B, "cmax": cmax, "max_delta": max(ds.values()),
            "viol_U": viol_U, "viol_M": viol_M, "argmax_c": [c for c, d in ds.items() if d == max(ds.values())][:5]}
if __name__ == '__main__':
    AMAX, BMIN, BMAX, CMULT, CADD, out = map(str, sys.argv[1:7])
    AMAX, BMIN, BMAX, CMULT, CADD = map(int, (AMAX, BMIN, BMAX, CMULT, CADD))
    pairs = [(a, b) for a in range(1, AMAX + 1) for b in range(max(a, BMIN), BMAX + 1)]
    with Pool(4) as pool, open(out, 'a') as f:
        for r in pool.imap_unordered(work, pairs, chunksize=1):
            f.write(json.dumps(r) + "\n"); f.flush()
