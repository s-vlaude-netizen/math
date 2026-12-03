"""Erdos problem 617 (Erdos-Gyarfas) as SAT.

A balanced r-colouring of K_{r^2+1}: every (r+1)-subset of vertices sees every colour on the edges it spans.
Variables x[e][c] (edge e has colour c); each edge exactly one colour; for every (r+1)-set S and colour c: OR_{e in S} x[e][c].

usage: python sat617.py r [--sym LEVEL] [--solver cadical153|glucose4|...] [--n N]
  N defaults to r^2+1; use N = r^2 to test the satisfiable case (balanced colouring of K_{r^2} exists for r = 2, 3 (affine plane order 3 has 4 parallel classes, hmm: see output)).
"""
import argparse, itertools, sys, time
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("r", type=int)
ap.add_argument("--n", type=int, default=None)
ap.add_argument("--sym", type=int, default=1, help="0: none; 1: vertex-0 colour degrees sorted + neighbours blocks")
ap.add_argument("--solver", default="cadical153")
ap.add_argument("--dimacs", default=None)
a = ap.parse_args()
r = a.r
N = a.n if a.n else r * r + 1
V = range(N)
edges = list(itertools.combinations(V, 2))
eid = {e: i for i, e in enumerate(edges)}
def var(e, c):
    return 1 + eid[e] * r + c
cl = []
for e in edges:
    cl.append([var(e, c) for c in range(r)])
    for c1 in range(r):
        for c2 in range(c1 + 1, r):
            cl.append([-var(e, c1), -var(e, c2)])
for S in itertools.combinations(V, r + 1):
    es = list(itertools.combinations(S, 2))
    for c in range(r):
        cl.append([var(e, c) for e in es])
nbase = len(cl)
if a.sym >= 1:
    # colour symmetry: the edges at vertex 0 (to vertices 1..N-1) are coloured in a non-increasing "first-use" order:
    # edge (0,1) has colour 0; edge (0,j) may use colour c only if some edge (0,i), i<j, uses colour c-1  (standard value precedence)
    for j in range(2, N):
        for c in range(1, r):
            cl.append([-var((0, j), c)] + [var((0, i), c - 1) for i in range(1, j)])
    cl.append([var((0, 1), 0)])
print(f"r={r} N={N}: {len(edges)*r} vars, {len(cl)} clauses ({nbase} base)", flush=True)
if a.dimacs:
    with open(a.dimacs, "w") as f:
        f.write(f"p cnf {len(edges)*r} {len(cl)}\n")
        for c in cl:
            f.write(" ".join(map(str, c)) + " 0\n")
    sys.exit(0)
t0 = time.time()
with Solver(name=a.solver, bootstrap_with=cl) as s:
    res = s.solve()
    print("SAT" if res else "UNSAT", f"{time.time()-t0:.1f}s", flush=True)
    if res:
        m = set(l for l in s.get_model() if l > 0)
        col = {}
        for e in edges:
            for c in range(r):
                if var(e, c) in m:
                    col[e] = c
        for u in V:
            print("".join("." if u == v else str(col[(min(u, v), max(u, v))]) for v in V))
        # verify
        for S in itertools.combinations(V, r + 1):
            seen = {col[e] for e in itertools.combinations(S, 2)}
            assert len(seen) == r, ("not balanced", S)
        print("verified balanced")
