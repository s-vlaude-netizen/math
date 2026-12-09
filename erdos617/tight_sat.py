"""How rigid are balanced colourings of K_{r^2}?  A colour class G_c (alpha <= r) has at least T = r^2 (r-1)/2 edges (Turan), with equality iff G_c is a
disjoint union of r copies of K_r ("tight").  The affine-plane colourings have r-1 tight colours and one "doubled" colour.
Question: for which t does a balanced r-colouring of K_{r^2} exist with exactly t tight colours?  (For r = 6 at most 3 tight colours are possible:
t pairwise edge-disjoint tight colours are t pairwise orthogonal partitions into 6-sets, a t-net of order 6, i.e. t-2 MOLS(6), and Tarry: none for t-2 = 2.)
usage: python tight_sat.py r t [--fixtight] [--solver cadical|glucose] [--maxsol K]
  colours 0..t-1 are tight (<= T edges), colours t..r-1 are not tight (>= T+1 edges); --fixtight additionally fixes colour 0 = the consecutive blocks.
"""
import argparse, itertools, sys, time
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

ap = argparse.ArgumentParser()
ap.add_argument("r", type=int); ap.add_argument("t", type=int)
ap.add_argument("--fixtight", action="store_true"); ap.add_argument("--solver", default="cadical153")
ap.add_argument("--print", action="store_true")
a = ap.parse_args()
r, t = a.r, a.t
N = r * r; T = r * r * (r - 1) // 2
edges = list(itertools.combinations(range(N), 2)); eidx = {e: i for i, e in enumerate(edges)}
var = lambda e, c: 1 + eidx[e] * r + c
nv = len(edges) * r
t0 = time.time()
s = Solver(name=a.solver)
for e in edges:
    s.add_clause([var(e, c) for c in range(r)])
    for c1 in range(r):
        for c2 in range(c1 + 1, r):
            s.add_clause([-var(e, c1), -var(e, c2)])
ncl = 0
for S in itertools.combinations(range(N), r + 1):
    pr = list(itertools.combinations(S, 2))
    for c in range(r):
        s.add_clause([var(e, c) for e in pr]); ncl += 1
print(f"r={r} N={N} T={T}: {len(edges)} edges, {ncl} balance clauses ({time.time()-t0:.1f} s)", flush=True)
top = nv
def card(lits, bound, kind):
    global top
    enc = CardEnc.atmost(lits, bound, top_id=top, encoding=EncType.seqcounter) if kind == "le" else CardEnc.atleast(lits, bound, top_id=top, encoding=EncType.seqcounter)
    for cl in enc.clauses: s.add_clause(cl)
    top = max(top, enc.nv)
for c in range(r):
    lits = [var(e, c) for e in edges]
    if c < t: card(lits, T, "le")
    else: card(lits, T + 1, "ge")
if a.fixtight and t >= 1:
    for e in edges:
        same = (e[0] // r == e[1] // r)
        s.add_clause([var(e, 0)] if same else [-var(e, 0)])
print(f"cardinality constraints added ({time.time()-t0:.1f} s); solving ...", flush=True)
res = s.solve()
print(f"r={r} t={t}: {'SAT' if res else 'UNSAT'} ({time.time()-t0:.1f} s)", flush=True)
if res:
    model = set(l for l in s.get_model() if l > 0)
    col = {e: next(c for c in range(r) if var(e, c) in model) for e in edges}
    cnt = [sum(1 for e in edges if col[e] == c) for c in range(r)]
    print("edges per colour:", cnt)
    import numpy as np
    M = -np.ones((N, N), dtype=np.int64)
    for (x, y), c in col.items(): M[x, y] = M[y, x] = c
    np.save(f"tight_r{r}_t{t}.npy", M)
