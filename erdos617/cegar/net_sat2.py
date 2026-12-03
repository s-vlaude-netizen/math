"""Vectorised version of net_sat.py (same problem, same encoding) for r = 6: colours 0,1,2 fixed to the rows/columns/symbols of a Latin square,
colours 3..r-1 free on the remaining pairs; all (r+1)-sets generate one clause per free colour (duplicates of the free-pair set removed by hashing).
usage: python net_sat2.py latin.txt [--out file.npy] [--seed S] [--nosym]"""
import argparse, itertools, sys, time, os
import numpy as np
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("latin"); ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default=None)
ap.add_argument("--nosym", action="store_true", help="no value-precedence symmetry breaking on the free colours")
ap.add_argument("--perm", type=int, default=0, help="random relabelling seed of the free pairs (changes variable order)")
a = ap.parse_args()
L = [[int(ch) for ch in line.strip()] for line in open(a.latin) if line.strip()]
r = len(L); N = r * r; F = r - 3
t0 = time.time()
def log(*x): print(f"[{time.time()-t0:6.0f} s]", *x, flush=True)
cellrow = np.arange(N) // r; cellcol = np.arange(N) % r
sym = np.array([L[i // r][i % r] for i in range(N)])
tight = (cellrow[:, None] == cellrow[None, :]) | (cellcol[:, None] == cellcol[None, :]) | (sym[:, None] == sym[None, :])
np.fill_diagonal(tight, False)
H = [(u, v) for u in range(N) for v in range(u + 1, N) if not tight[u, v]]
if a.perm:
    rng0 = np.random.default_rng(a.perm); order = rng0.permutation(len(H)); H = [H[i] for i in order]
hid = -np.ones((N, N), dtype=np.int16)
for k, (u, v) in enumerate(H): hid[u, v] = hid[v, u] = k
log(f"r={r}: {len(H)} free pairs, {F} free colours")
rng = np.random.default_rng(12345)
wt = rng.integers(1, 2**62, size=len(H), dtype=np.int64)
wext = np.concatenate([wt, [0]])            # index -1 -> weight 0
pairs_idx = [(x, y) for x in range(r + 1) for y in range(x + 1, r + 1)]
npairs = len(pairs_idx)
allG = []; allH = []
it = itertools.combinations(range(N), r + 1)
total = 0
while True:
    block = list(itertools.islice(it, 400000))
    if not block: break
    S = np.array(block, dtype=np.int16)
    G = np.empty((len(S), npairs), dtype=np.int16)
    for q, (x, y) in enumerate(pairs_idx): G[:, q] = hid[S[:, x], S[:, y]]
    h = wext[G.astype(np.int64)].sum(axis=1)            # wext[-1] = last element = 0
    allG.append(G); allH.append(h); total += len(S)
log(f"{total} sets enumerated")
hashes = np.concatenate(allH); del allH
uh, idx = np.unique(hashes, return_index=True)
G = np.concatenate(allG)[idx]; del allG, hashes
cnt = (G >= 0).sum(axis=1)
log(f"{len(G)} distinct free-pair sets; free pairs per set: min {cnt.min()} mean {cnt.mean():.1f} max {cnt.max()}")
assert cnt.min() > 0
G.sort(axis=1)                                          # -1 entries first
# inclusion-minimal reduction is skipped (cost); clauses over supersets are redundant but harmless
var = lambda k, c: 1 + k * F + (c - 3)
s = Solver(name=a.solver)
for k in range(len(H)):
    s.add_clause([var(k, c) for c in range(3, r)])
    for c1 in range(3, r):
        for c2 in range(c1 + 1, r): s.add_clause([-var(k, c1), -var(k, c2)])
if not a.nosym:
    for k in range(len(H)):
        for c in range(4, r): s.add_clause([-var(k, c)] + [var(j, c - 1) for j in range(k)])
log("base clauses added; adding the balance clauses ...")
nadd = 0
for start in range(0, len(G), 100000):
    for row in G[start:start + 100000].tolist():
        ks = [k for k in row if k >= 0]
        for c in range(3, r):
            s.add_clause([1 + k * F + (c - 3) for k in ks])
        nadd += 1
    if (start // 100000) % 20 == 0: log(f"{nadd} sets loaded")
del G, idx, uh, cnt
import gc; gc.collect()
log(f"loaded {nadd * F} balance clauses; solving ...")
res = s.solve()
log("SAT" if res else "UNSAT")
if res:
    model = set(l for l in s.get_model() if l > 0)
    M = -np.ones((N, N), dtype=np.int64)
    for u in range(N):
        for v in range(u + 1, N):
            if tight[u, v]:
                if cellrow[u] == cellrow[v]: c = 0
                elif cellcol[u] == cellcol[v]: c = 1
                else: c = 2
            else:
                k = int(hid[u, v]); c = next(cc for cc in range(3, r) if var(k, cc) in model)
            M[u, v] = M[v, u] = c
    out = a.out or a.latin.replace(".txt", "_completed.npy")
    np.save(out, M)
    log("edges per colour:", [int((M == c).sum() // 2) for c in range(r)], "saved", out)
