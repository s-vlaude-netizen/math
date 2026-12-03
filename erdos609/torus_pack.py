"""Continuous version of the pullback construction (README.md, item 16).

Points x_1..x_N of the torus T^k = (R/Z)^k such that any two have torus sup-distance > j/(2j+1), i.e. in some coordinate c their difference lies in the open middle interval (j/(2j+1), (j+1)/(2j+1)) mod 1.
Colour the pair {i, i'} by such a coordinate c.  A sum of l <= 2j+1 elements of the middle interval lies strictly between l j/(2j+1) and l (j+1)/(2j+1) and so is not an integer for odd l <= 2j+1;
hence no colour class has an odd closed walk of length <= 2j+1, and N = 2^k+1 such points give a k-colouring of K_{2^k+1} with odd girth >= 2j+3 in every class, i.e. L(k) >= 2j+3.
(j = 3: odd girth >= 9, interval (3/7, 4/7).)  For k = 4, N = 17 and j = 3 no such points exist (L(4) = 7); the Z_17 lattice with multipliers (3, 5, 6, 7) has minimum sup-distance 7/17.

This script is a local search: penalty = sum over pairs of (s - best coordinate distance)^2 for pairs whose best coordinate distance is below the target s; each violating pair pushes its two points apart in its best coordinate;
random restarts, step size annealing, a little noise.  If the penalty reaches 0 the points are rounded to the integer grid Z_M with M = (2j+1) * 10^6 (so that s*M is an integer) and re-checked in exact integer arithmetic
(every pair needs a coordinate with torus distance > j * 10^6); the integer points are then printed and written to --out.
usage: python torus_pack.py k N j [--seed S] [--iters I] [--restarts R] [--out FILE] [--s0 S]        (default: target s = j/(2j+1) + 1e-6)"""
import sys, time, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("k", type=int); ap.add_argument("N", type=int); ap.add_argument("j", type=int)
ap.add_argument("--seed", type=int, default=1); ap.add_argument("--iters", type=int, default=20000); ap.add_argument("--restarts", type=int, default=20)
ap.add_argument("--out", default=None); ap.add_argument("--s0", type=float, default=None)
a = ap.parse_args()
k, N, j = a.k, a.N, a.j
s = a.s0 if a.s0 is not None else j / (2 * j + 1) + 1e-6
rng = np.random.default_rng(a.seed)
iu, ju = np.triu_indices(N, 1)

def tdist(X):
    """torus distances per pair and coordinate: array (pairs, k), and signed wrapped differences"""
    dlt = X[iu] - X[ju]
    dlt -= np.round(dlt)                         # in [-1/2, 1/2]
    return np.abs(dlt), dlt

def penalty(X):
    d, dlt = tdist(X)
    best = d.max(axis=1)
    v = np.maximum(0.0, s - best)
    return float((v ** 2).sum()), int((v > 0).sum()), float(best.min())

best_overall = (1e9, None)
t0 = time.time()
for r in range(a.restarts):
    X = rng.random((N, k))
    eta = 0.5
    for it in range(a.iters):
        d, dlt = tdist(X)
        cstar = d.argmax(axis=1)
        best = d[np.arange(len(iu)), cstar]
        viol = s - best
        mask = viol > 0
        if not mask.any(): break
        idx = np.nonzero(mask)[0]
        c = cstar[idx]
        sg = np.sign(dlt[idx, c]); sg[sg == 0] = rng.choice([-1.0, 1.0], size=(sg == 0).sum())
        push = eta * viol[idx] * sg
        G = np.zeros_like(X)
        np.add.at(G, (iu[idx], c), push)
        np.add.at(G, (ju[idx], c), -push)
        X = (X + G / 2 + rng.normal(0, 0.002 * (1 - it / a.iters), X.shape)) % 1.0
        if it % 200 == 199: eta = max(0.05, eta * 0.97)
    pen, nviol, mind = penalty(X)
    print(f"restart {r}: penalty {pen:.3e}, violating pairs {nviol}, min sup-distance {mind:.5f} (target {s:.5f}) ({time.time()-t0:.0f} s)", flush=True)
    if pen < best_overall[0]: best_overall = (pen, X.copy())
    if nviol == 0: break
pen, X = best_overall
M = (2 * j + 1) * 10 ** 6
P = np.round(X * M).astype(np.int64) % M
def exact_ok(P):
    bad = 0
    for u in range(N):
        diff = np.abs(P[u + 1:] - P[u]); diff = np.minimum(diff, M - diff)
        bad += int((diff.max(axis=1) <= j * 10 ** 6).sum())
    return bad
bad = exact_ok(P)
print(f"integer grid Z_M (M = {M}): pairs without a coordinate at torus distance > {j}*10^6: {bad}")
if bad == 0:
    print("SOLUTION: %d points in T^%d, pairwise sup-distance > %d/%d" % (N, k, j, 2 * j + 1))
    if a.out:
        with open(a.out, "w") as f:
            f.write(f"# {N} points in Z_M^{k}, M = {M}; any two have a coordinate at torus distance > {j * 10**6}\n")
            for row in P: f.write(" ".join(map(str, row)) + "\n")
