"""Balanced r-colourings of K_{r^2} in which colours 0,1,2 are the rows / columns / symbols classes of a given Latin square of order r (a 3-net;
for r = 6 this is the largest possible number of tight colours) and colours 3..r-1 are free.
Direct SAT: variables only for the pairs of cells not on a common line; for every (r+1)-set of cells and every free colour one clause over its free pairs
(the tight colours are automatically seen by pigeonhole).  usage: python net_sat.py latin.txt [--dimacs file] [--time sec]
"""
import argparse, itertools, sys, time
import numpy as np
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("latin"); ap.add_argument("--solver", default="cadical153"); ap.add_argument("--dimacs", default=None)
ap.add_argument("--out", default=None)
a = ap.parse_args()
L = [[int(ch) for ch in line.strip()] for line in open(a.latin) if line.strip()]
r = len(L); N = r * r; F = r - 3
t0 = time.time()
tight = np.zeros((N, N), dtype=bool)
for u in range(N):
    for v in range(u + 1, N):
        (i1, j1), (i2, j2) = divmod(u, r), divmod(v, r)
        if i1 == i2 or j1 == j2 or L[i1][j1] == L[i2][j2]: tight[u, v] = tight[v, u] = True
H = [(u, v) for u in range(N) for v in range(u + 1, N) if not tight[u, v]]
hid = -np.ones((N, N), dtype=np.int64)
for k, (u, v) in enumerate(H): hid[u, v] = hid[v, u] = k
print(f"r={r}: {len(H)} free pairs (degree {len(H)*2//N} in the free graph), {F} free colours", flush=True)
rng = np.random.default_rng(12345)
wt = rng.integers(1, 2**62, size=len(H), dtype=np.int64)       # random 62-bit weights; the hash of a set is the wrapping sum over its free pairs
wfull = np.zeros((N, N), dtype=np.int64)
for k, (u, v) in enumerate(H): wfull[u, v] = wfull[v, u] = wt[k]
pairs_idx = [(x, y) for x in range(r + 1) for y in range(x + 1, r + 1)]
def chunks(chunk=250000):
    it = itertools.combinations(range(N), r + 1)
    while True:
        block = list(itertools.islice(it, chunk))
        if not block: return
        yield np.array(block, dtype=np.int64)
hashes = []
for S in chunks():
    h = np.zeros(len(S), dtype=np.int64)
    for x, y in pairs_idx: h += wfull[S[:, x], S[:, y]]
    hashes.append(h)
hashes = np.concatenate(hashes)
uh, first = np.unique(hashes, return_index=True)
first_set = set(first.tolist())
print(f"{len(hashes)} sets, {len(uh)} distinct free-pair sets ({time.time()-t0:.0f} s)", flush=True)
# second pass: collect the distinct free-pair sets
sets_free = []
base = 0
for S in chunks():
    idx = [i for i in range(len(S)) if (base + i) in first_set] if False else None
    sel = np.isin(np.arange(base, base + len(S)), first, assume_unique=False)
    for row in S[sel]:
        fr = sorted(set(int(hid[row[x], row[y]]) for x, y in pairs_idx if hid[row[x], row[y]] >= 0))
        sets_free.append(tuple(fr))
    base += len(S)
sizes = np.array([len(x) for x in sets_free])
print(f"free-pair set sizes: min {sizes.min()}, mean {sizes.mean():.1f}, max {sizes.max()}; empty: {(sizes==0).sum()} ({time.time()-t0:.0f} s)", flush=True)
if (sizes == 0).any():
    print("UNSAT trivially: a set whose pairs are all tight"); sys.exit()
# keep only inclusion-minimal sets (a clause over a superset is implied)
order = np.argsort(sizes, kind="stable")
bysize = {}
for i in order: bysize.setdefault(int(sizes[i]), []).append(sets_free[i])
var = lambda k, c: 1 + k * F + (c - 3)
nv = len(H) * F
clauses = []
for k in range(len(H)):
    clauses.append([var(k, c) for c in range(3, r)])
    for c1 in range(3, r):
        for c2 in range(c1 + 1, r): clauses.append([-var(k, c1), -var(k, c2)])
# symmetry breaking among the free colours: value precedence over the free pairs in index order
for k in range(len(H)):
    for c in range(4, r): clauses.append([-var(k, c)] + [var(j, c - 1) for j in range(k)])
kept = 0
for sz in sorted(bysize):
    for fs in bysize[sz]:
        for c in range(3, r): clauses.append([var(k, c) for k in fs])
        kept += 1
print(f"{kept} clause groups -> {len(clauses)} clauses ({time.time()-t0:.0f} s)", flush=True)
if a.dimacs:
    with open(a.dimacs, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for cl in clauses: f.write(" ".join(map(str, cl)) + " 0\n")
    print("written", a.dimacs); sys.exit()
s = Solver(name=a.solver)
for cl in clauses: s.add_clause(cl)
print(f"loaded ({time.time()-t0:.0f} s); solving ...", flush=True)
res = s.solve()
print(("SAT" if res else "UNSAT"), f"({time.time()-t0:.0f} s)", flush=True)
if res:
    model = set(l for l in s.get_model() if l > 0)
    M = -np.ones((N, N), dtype=np.int64)
    for u in range(N):
        for v in range(u + 1, N):
            (i1, j1), (i2, j2) = divmod(u, r), divmod(v, r)
            if i1 == i2: c = 0
            elif j1 == j2: c = 1
            elif L[i1][j1] == L[i2][j2]: c = 2
            else:
                k = hid[u, v]; c = next(cc for cc in range(3, r) if var(k, cc) in model)
            M[u, v] = M[v, u] = c
    np.save(a.out or a.latin.replace(".txt", "_completed.npy"), M)
    print("edges per colour:", [int((M == c).sum() // 2) for c in range(r)])
