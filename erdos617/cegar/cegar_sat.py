"""CEGAR (lazy clause generation) search for a balanced r-colouring of K_{r^2}, optionally with structure fixed.

variables x[e][c] (edge e of K_N gets colour c), one colour per edge; the balance clauses "the (r+1)-set S sees colour c" (an OR over the C(r+1,2) edges
of S) are added only when the current candidate colouring violates them (S independent in colour c), found by libfindviol.so.
usage: python cegar_sat.py r [--tight t] [--seed s] [--maxper k] [--time sec] [--turan] [--block6 blocks]
  --tight t   colours 0..t-1 are fixed to the first t parallel classes of the ROWS/COLS/SYMBOLS net of the Latin square read from --latin file (r = 6)
  --fixblocks colour 0 is fixed to the consecutive blocks of size r (one tight colour)
  --turan     add cardinality constraints  e(G_c) >= r^2 (r-1)/2  for every colour (Turan)
"""
import argparse, ctypes, itertools, sys, time, os
import numpy as np
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

ap = argparse.ArgumentParser()
ap.add_argument("r", type=int); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--maxper", type=int, default=300)
ap.add_argument("--time", type=int, default=3600); ap.add_argument("--turan", action="store_true"); ap.add_argument("--fixblocks", action="store_true")
ap.add_argument("--solver", default="cadical153"); ap.add_argument("--latin", default=None, help="file with the 6x6 Latin square (rows of digits): colours 0,1,2 = rows, columns, symbols")
ap.add_argument("--out", default=None)
a = ap.parse_args()
r = a.r; N = r * r; T = r * r * (r - 1) // 2
lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), "libfindviol.so"))
lib.find_violations.restype = ctypes.c_int
edges = list(itertools.combinations(range(N), 2)); eidx = {e: i for i, e in enumerate(edges)}
var = lambda e, c: 1 + eidx[e] * r + c
s = Solver(name=a.solver)
top = len(edges) * r
for e in edges:
    s.add_clause([var(e, c) for c in range(r)])
    for c1 in range(r):
        for c2 in range(c1 + 1, r):
            s.add_clause([-var(e, c1), -var(e, c2)])
fixed = {}
if a.fixblocks:
    for e in edges:
        if e[0] // r == e[1] // r: s.add_clause([var(e, 0)])
        else: s.add_clause([-var(e, 0)])
if a.latin:
    L = [[int(ch) for ch in line.strip()] for line in open(a.latin) if line.strip()]
    assert len(L) == r and all(len(row) == r for row in L)
    # points = cells (i, j) -> vertex i*r + j; colour 0: same row, colour 1: same column, colour 2: same symbol
    for e in edges:
        (i1, j1), (i2, j2) = divmod(e[0], r), divmod(e[1], r)
        cl = None
        if i1 == i2: cl = 0
        elif j1 == j2: cl = 1
        elif L[i1][j1] == L[i2][j2]: cl = 2
        if cl is not None: s.add_clause([var(e, cl)])
        else:
            for c in range(3): s.add_clause([-var(e, c)])
if a.turan:
    for c in range(r):
        enc = CardEnc.atleast([var(e, c) for e in edges], T, top_id=top, encoding=EncType.seqcounter)
        for cl in enc.clauses: s.add_clause(cl)
        top = max(top, enc.nv)
t0 = time.time()
maxout = a.maxper * r
om = (ctypes.c_uint64 * maxout)(); oc = (ctypes.c_int * maxout)()
col = np.zeros((N, N), dtype=np.uint8)
rounds = 0; nclauses = 0; seen = set()
best = None
while True:
    if time.time() - t0 > a.time:
        print(f"TIME LIMIT after {rounds} rounds, {nclauses} lazy clauses", flush=True); break
    ok = s.solve()
    if not ok:
        print(f"UNSAT after {rounds} rounds, {nclauses} lazy clauses ({time.time()-t0:.0f} s)", flush=True); break
    model = s.get_model()
    pos = set(l for l in model if 0 < l <= len(edges) * r)
    for e in edges:
        i = eidx[e]
        for c in range(r):
            if (1 + i * r + c) in pos:
                col[e[0], e[1]] = col[e[1], e[0]] = c; break
    n = lib.find_violations(N, r, col.ctypes.data_as(ctypes.c_void_p), r, a.maxper, a.seed * 100003 + rounds, om, oc)
    rounds += 1
    if n == 0:
        print(f"SAT: balanced {r}-colouring of K_{N} found after {rounds} rounds, {nclauses} lazy clauses ({time.time()-t0:.0f} s)", flush=True)
        np.save(a.out or f"cegar_r{r}_found.npy", col.astype(np.int64) - np.where(np.eye(N, dtype=bool), 1, 0))
        break
    added = 0
    for k in range(n):
        m = om[k]; c = oc[k]
        key = (m, c)
        if key in seen: continue
        seen.add(key)
        vs = [v for v in range(N) if m >> v & 1]
        s.add_clause([var(e, c) for e in itertools.combinations(vs, 2)])
        added += 1
    nclauses += added
    if rounds % 20 == 0 or rounds < 5:
        print(f"round {rounds}: {n} violations found, {added} new clauses, total lazy {nclauses}, {time.time()-t0:.0f} s", flush=True)
