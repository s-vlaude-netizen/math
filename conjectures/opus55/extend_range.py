#!/usr/bin/env python3
"""For every fixed tuple of the held-out multi-leg run whose max over d fell short of beta, compute the longer free legs
dmax < d <= DMAX and report the first d that reaches beta and any violation (delta > beta).
usage: extend_range.py DMAX     (reads data/multileg_heldout_k*.jsonl; the 14 tuples of the committed run reach beta at d = 43..101)"""
import sys, os, json, glob, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../probes/spiders'), H]
from multileg import beta_gen, delta
from multiprocessing import Pool

def job(a):
    L, d = a; return L, d, delta(L + (d,))

if __name__ == '__main__':
    DMAX = int(sys.argv[1]); bad = []
    for fn in sorted(glob.glob(os.path.join(H, 'data', 'multileg_heldout_k*.jsonl'))):
        for line in open(fn):
            r = json.loads(line)
            if r["max_delta"] != r["beta"]: bad.append((tuple(r["L"]), r["dmax"], r["max_delta"]))
    t0 = time.time(); jobs = [(L, d) for L, dm, mx in bad for d in range(dm + 1, DMAX + 1)]
    best = {L: [mx, None, 0] for L, dm, mx in bad}          # best delta, first d reaching beta, number of violations
    with Pool(4) as P:
        for L, d, dl in P.imap_unordered(job, jobs, chunksize=4):
            b = best[L]
            if dl > beta_gen(L): b[2] += 1
            b[0] = max(b[0], dl)
            if dl == beta_gen(L) and (b[1] is None or d < b[1]): b[1] = d
    for L, dm, mx in sorted(bad):
        print(L, "beta", beta_gen(L), "max delta for d<=%d was %d; d<=%d: %d; first d reaching beta: %s; violations: %d" % (dm, mx, DMAX, best[L][0], best[L][1], best[L][2]))
    print(round(time.time() - t0), "s;", len(jobs), "polynomials")
