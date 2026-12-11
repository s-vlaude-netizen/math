#!/usr/bin/env python3
"""Independent cross-checks (no python-flint): (1) real-rooted spiders counted via ALL trees from nauty +
sympy exact real_roots, vs python-flint count in probes/spiders/spiders.py; (2) the six-sine formula
4g = s_{M-2}+s_{M-4}-s_M-s_{p+q-r}-s_{p+r-q}-s_{q+r-p} against the polynomial.   usage: crosscheck_independent.py NMAX"""
import sys, subprocess, math, random
sys.path.insert(0, '../probes'); sys.path.insert(0, '../probes/spiders')
from trees_indep import parse_par, indep_poly
from trees_rr_structure import newton_ok, exact_real_rooted
from spiders import spider_poly, real_rooted, partitions
NMAX = int(sys.argv[1])
for n in range(5, NMAX + 1):
    cnt_trees = 0; n_sp = 0
    for l in subprocess.run(['nauty-gentreeg', '-p', str(n), '-q'], capture_output=True, text=True).stdout.split('\n'):
        if not l.strip(): continue
        nn, adj = parse_par(l)
        if sum(1 for a in adj if len(a) >= 3) != 1: continue        # exactly one branch vertex = spider with >=3 legs
        n_sp += 1
        c = indep_poly(nn, adj)
        if newton_ok(c) and exact_real_rooted(c): cnt_trees += 1
    cnt_flint = sum(1 for lam in partitions(n - 1) if len(lam) >= 3 and real_rooted(spider_poly(lam)))
    npart = sum(1 for lam in partitions(n - 1) if len(lam) >= 3)
    print(f"n={n}: spiders from nauty={n_sp} (partitions={npart})  real-rooted: sympy-on-trees={cnt_trees}  flint-on-partitions={cnt_flint}  {'OK' if cnt_trees==cnt_flint and n_sp==npart else 'MISMATCH'}", flush=True)
# six-sine formula
random.seed(1); worst = 0.0
for _ in range(200):
    p, q, r = [random.randint(1, 15) for _ in range(3)]
    phi = random.uniform(0.05, 1.5); c = math.cos(phi); x = -1 / (4 * c * c)
    co = [int(t) for t in spider_poly((p, q, r)).coeffs()]
    val = sum(t * x ** i for i, t in enumerate(co))
    M = p + q + r + 6; s = lambda k: math.sin(k * phi)
    g = (s(M - 2) + s(M - 4) - s(M) - s(p + q - r) - s(p + r - q) - s(q + r - p)) / 4
    pred = g / ((2 * c) ** (p + q + r) * math.sin(2 * phi) ** 3)
    worst = max(worst, abs(val - pred) / max(1, abs(val)))
print("six-sine formula: max relative error over 200 random (p,q,r,phi):", worst)
