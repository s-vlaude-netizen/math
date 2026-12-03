"""Erdos problem 609 (Erdos-Graham): L(k) = smallest l such that every k-colouring of K_{2^k+1} has a monochromatic odd cycle of length <= l.
L(k) = max over k-colourings c of K_{2^k+1} of the length s(c) of the shortest monochromatic odd cycle.
This script decides by SAT whether there is a k-colouring of K_N (N = 2^k+1 by default) with NO monochromatic odd cycle of length <= L
(then L(k) > L).   usage: python oddcycle_sat.py k L [--n N] [--solver cadical153]"""
import argparse, itertools, sys, time
from pysat.solvers import Solver
ap = argparse.ArgumentParser()
ap.add_argument("k", type=int); ap.add_argument("L", type=int)
ap.add_argument("--n", type=int, default=None); ap.add_argument("--solver", default="cadical153")
a = ap.parse_args()
k, L = a.k, a.L
N = a.n if a.n else 2 ** k + 1
V = range(N)
eid = {}
for u, v in itertools.combinations(V, 2):
    eid[(u, v)] = len(eid)
def var(u, v, c):
    if u > v: u, v = v, u
    return 1 + eid[(u, v)] * k + c
cl = []
for (u, v) in eid:
    cl.append([var(u, v, c) for c in range(k)])
    for c1 in range(k):
        for c2 in range(c1 + 1, k):
            cl.append([-var(u, v, c1), -var(u, v, c2)])
ncyc = 0
for l in range(3, L + 1, 2):
    for S in itertools.combinations(V, l):
        first = S[0]
        for perm in itertools.permutations(S[1:]):
            if perm[0] > perm[-1]:       # each cycle once (fix direction)
                continue
            cyc = (first,) + perm
            ncyc += 1
            for c in range(k):
                cl.append([-var(cyc[i], cyc[(i + 1) % l], c) for i in range(l)])
# symmetry breaking (colour of edge (0,1) is 0)
cl.append([var(0, 1, 0)])
print(f"k={k} N={N} L={L}: {len(eid)*k} vars, {len(cl)} clauses, {ncyc} odd cycles", flush=True)
t0 = time.time()
with Solver(name=a.solver, bootstrap_with=cl) as s:
    r = s.solve()
    print("SAT (colouring without monochromatic odd cycles of length <= %d exists, so L(%d) > %d)" % (L, k, L) if r else "UNSAT (every %d-colouring of K_%d has a monochromatic odd cycle of length <= %d, so L(%d) <= %d)" % (k, N, L, k, L), f"{time.time()-t0:.1f}s", flush=True)
    if r:
        m = set(x for x in s.get_model() if x > 0)
        col = {}
        for (u, v) in eid:
            for c in range(k):
                if var(u, v, c) in m: col[(u, v)] = c
        for u in V:
            print("".join("." if u == v else str(col[(min(u, v), max(u, v))]) for v in V))
