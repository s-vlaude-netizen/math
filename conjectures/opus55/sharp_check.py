#!/usr/bin/env python3
"""Extend the c-range for one pair (a,b): histogram of delta(S(a,b,c)) for c0<=c<=c1, first c reaching beta(a,b),
and any violation delta > beta.  usage: sharp_check.py a b c0 c1 [processes].  Used for the two pairs that did not reach
beta within c <= 2b+20 in the second held-out run: (20,34) reaches beta=7 at c=91, (20,38) reaches beta=8 at c=99."""
import sys, time
import os; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../probes/spiders'), H]
from spiders import spider_poly
from beta import beta
from multiprocessing import Pool
def delta(legs):
    return sum(m for r, m in spider_poly(legs).complex_roots() if r.imag != 0) // 2
def job(t): return t, delta(t)
if __name__ == '__main__':
    a, b, c0, c1 = map(int, sys.argv[1:5]); B = beta(a, b); t0 = time.time()
    with Pool(int(sys.argv[5]) if len(sys.argv) > 5 else 2) as P:
        hits = []; hist = {}
        for (t, d) in P.imap(job, [(a, b, c) for c in range(c0, c1 + 1)], chunksize=2):
            hist[d] = hist.get(d, 0) + 1
            if d >= B: hits.append(t[2])
            if d > B: print("VIOLATION", t, d, B, flush=True)
    print((a, b), "beta", B, "c in", (c0, c1), "hist", dict(sorted(hist.items())), "first c with delta>=beta:", hits[:8], round(time.time() - t0, 1), "s", flush=True)
