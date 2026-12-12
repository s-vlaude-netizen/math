#!/usr/bin/env python3
"""EXPERIMENT: does the Opus 5.5 Hypothesis extend to spiders with m >= 4 legs?

Generalised crossing number of k fixed legs L = (l_1..l_k); the (k+1)-th leg d is free:
    beta_gen(L) = sum over distinct zeros z of prod F_{l_i} of
                  floor(k_z / 2)  +  [ k_z odd  and  prod over legs i NOT vanishing at z of R_{l_i}(z) < 0 ],
k_z = number of legs of L whose path polynomial F_l vanishes at z, R_l = F_{l-1}/F_l.
(Heuristic origin: a k_z-fold zero of the winding curve is perturbed into k_z simple crossings that alternate in
direction. For k = 2 this is exactly beta(a,b) of beta.py.)
Tests on all spiders S(L + [d]), d = 1..dmax:
  (U) delta <= beta_gen(L);  (M) delta <= min_j beta_gen(legs minus leg j);  (S) max_d delta == beta_gen(L).
usage: multileg.py K LMAX DMULT DADD OUT.jsonl   (all sorted fixed K-tuples with entries <= LMAX; dmax = DMULT*max(L)+DADD)"""
import sys, os, json
from fractions import Fraction as Fr
from collections import defaultdict
from itertools import combinations_with_replacement
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../probes/spiders'), H]
from spiders import spider_poly
from beta import sgn_sin_pi

def beta_gen(L):
    """Refined generalised crossing number (local factorisation at coincident zeros).
    At a zero angle t (phi = pi t): k = #legs with F_l(z)=0 (order of A = prod s_{l+2}), q = #legs with F_{l-1}(z)=0 (order of
    B = (2cos)^(m-2) prod s_{l+1}).  If q >= k there is no crossing (cost 0).  Else k' = k-q and
        cost = floor(k'/2) + [k' odd and alpha*beta > 0]            (alpha, beta = leading coefficients of A, B at phi*)
    For q = 0 and k = 1, 2 this is exactly the 3-leg beta(a,b)."""
    ts = set()
    for l in L:
        for j in range(1, (l + 1) // 2 + 1):
            ts.add(Fr(j, l + 2))
    total = 0
    for t in ts:
        k = sum(1 for l in L if ((l + 2) * t).denominator == 1)
        q = sum(1 for l in L if ((l + 1) * t).denominator == 1)
        if q >= k:
            continue
        kp = k - q; total += kp // 2
        if kp % 2 == 1:
            sa = sb = 1
            for l in L:
                u, w = (l + 2) * t, (l + 1) * t
                sa *= (-1) ** int(u) if u.denominator == 1 else sgn_sin_pi(u)
                sb *= (-1) ** int(w) if w.denominator == 1 else sgn_sin_pi(w)
            if sa * sb > 0:
                total += 1
    return total

def beta_gen_v1(L):
    """First version (no coincidence correction): cost floor(k/2) + [k odd and prod of R over non-vanishing legs < 0]."""
    V = defaultdict(list)
    for i, l in enumerate(L):
        for j in range(1, (l + 1) // 2 + 1):
            V[Fr(j, l + 2)].append(i)
    total = 0
    for t, idx in V.items():
        k = len(idx); total += k // 2
        if k % 2 == 1:
            p = 1
            for i, l in enumerate(L):
                if i not in idx:
                    p *= sgn_sin_pi((l + 1) * t) * sgn_sin_pi((l + 2) * t)
            if p < 0: total += 1
    return total

def delta(legs):
    return sum(m for r, m in spider_poly(tuple(legs)).complex_roots() if r.imag != 0) // 2

def work(L):
    B = beta_gen(L); dmax = DMULT * max(L) + DADD; ds = {}
    for d in range(1, dmax + 1):
        ds[d] = delta(L + (d,))
    allL = lambda d: L + (d,)
    M = {d: min(beta_gen(allL(d)[:j] + allL(d)[j + 1:]) for j in range(len(L) + 1)) for d in ds}
    mx = max(ds.values())
    return {"L": list(L), "beta": B, "dmax": dmax, "max_delta": mx, "argmax_d": [d for d in ds if ds[d] == mx][:5],
            "viol_U": [d for d in ds if ds[d] > B], "viol_M": [d for d in ds if ds[d] > M[d]]}

if __name__ == '__main__':
    K, LMAX, DMULT, DADD = map(int, sys.argv[1:5]); out = sys.argv[5]
    tuples = list(combinations_with_replacement(range(1, LMAX + 1), K))
    with Pool(4) as P, open(out, 'a') as f:
        for r in P.imap_unordered(work, tuples, chunksize=1):
            f.write(json.dumps(r) + "\n"); f.flush()
