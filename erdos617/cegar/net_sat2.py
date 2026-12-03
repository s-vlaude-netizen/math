"""Vectorised version of net_sat.py (same problem, same encoding) for r = 6: colours 0,1,2 fixed to the rows/columns/symbols of a Latin square,
colours 3..r-1 free on the remaining pairs; all (r+1)-sets generate one clause per free colour (duplicates of the free-pair set removed by hashing).
Memory: stage 1 (numpy, about 2 GB peak) writes the matrix of distinct free-pair sets to --gdir and re-executes the script as stage 2, which memory-maps it and
feeds CaDiCaL (about 3 GB for 25M clauses), so no numpy garbage stays resident.
usage: python net_sat2.py latin.txt [--fixed 1|2|3] [--out file.npy] [--perm S] [--nosym] [--gdir DIR]"""
import argparse, itertools, sys, time, os
import numpy as np
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("latin"); ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default=None)
ap.add_argument("--nosym", action="store_true", help="no value-precedence symmetry breaking on the free colours")
ap.add_argument("--fixed", type=int, default=3, help="number of fixed tight colours: 1 = rows, 2 = rows and columns, 3 = rows, columns, symbols (default)")
ap.add_argument("--perm", type=int, default=0, help="random relabelling seed of the free pairs (changes variable order)")
ap.add_argument("--sbl", action="store_true", help="lex-leader symmetry breaking for the vertex permutations that preserve the fixed classes (fixed = 1: within-block transpositions and block swaps; fixed = 2: row swaps, column swaps, transpose)")
ap.add_argument("--load-G", dest="load_G", default=None, help="(internal) stage 2: memory-map the matrix of distinct free-pair sets written by stage 1")
ap.add_argument("--gdir", default=os.environ.get("NETSAT_GDIR", "/tmp"), help="where stage 1 writes the set matrix (about 350 MB for r = 6)")
a = ap.parse_args()
L = [[int(ch) for ch in line.strip()] for line in open(a.latin) if line.strip()]
r = len(L); N = r * r; M0 = a.fixed; F = r - M0
t0 = time.time()
def log(*x): print(f"[{time.time()-t0:6.0f} s]", *x, flush=True)
cellrow = np.arange(N) // r; cellcol = np.arange(N) % r
sym = np.array([L[i // r][i % r] for i in range(N)])
tight = (cellrow[:, None] == cellrow[None, :])
if M0 >= 2: tight |= (cellcol[:, None] == cellcol[None, :])
if M0 >= 3: tight |= (sym[:, None] == sym[None, :])
np.fill_diagonal(tight, False)
H = [(u, v) for u in range(N) for v in range(u + 1, N) if not tight[u, v]]
if a.perm:
    rng0 = np.random.default_rng(a.perm); order = rng0.permutation(len(H)); H = [H[i] for i in order]
hid = -np.ones((N, N), dtype=np.int16)
for k, (u, v) in enumerate(H): hid[u, v] = hid[v, u] = k
log(f"r={r}: {len(H)} free pairs, {F} free colours")
if a.load_G is None:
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
    base = os.path.basename(a.latin).replace('.txt', '')
    gpath = os.path.join(a.gdir, f'G_{base}_f{M0}_p{a.perm}.npy')
    np.save(gpath, G)
    log(f'stage 1 done, set matrix saved to {gpath}; restarting as stage 2')
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable] + sys.argv + ['--load-G', gpath])
G = np.load(a.load_G, mmap_mode='r')
log(f'stage 2: {len(G)} distinct free-pair sets memory-mapped')
# inclusion-minimal reduction is skipped (cost); clauses over supersets are redundant but harmless
var = lambda k, c: 1 + k * F + (c - M0)
nxtv = len(H) * F + 1
s = Solver(name=a.solver)
for k in range(len(H)):
    s.add_clause([var(k, c) for c in range(M0, r)])
    for c1 in range(M0, r):
        for c2 in range(c1 + 1, r): s.add_clause([-var(k, c1), -var(k, c2)])
if not a.nosym:
    for k in range(len(H)):
        for c in range(M0 + 1, r): s.add_clause([-var(k, c)] + [var(j, c - 1) for j in range(k)])
if a.sbl and M0 in (1, 2):
    gens = []
    def swap_perm(pairs):
        p = list(range(N))
        for x, y in pairs: p[x], p[y] = p[y], p[x]
        return p
    if M0 == 1:
        for blk in range(r):
            for i, j in itertools.combinations(range(blk * r, blk * r + r), 2): gens.append(swap_perm([(i, j)]))
        for b1, b2 in itertools.combinations(range(r), 2):
            gens.append(swap_perm([(b1 * r + t, b2 * r + t) for t in range(r)]))
    else:
        for r1, r2 in itertools.combinations(range(r), 2): gens.append(swap_perm([(r1 * r + c, r2 * r + c) for c in range(r)]))      # swap two rows
        for c1, c2 in itertools.combinations(range(r), 2): gens.append(swap_perm([(rr * r + c1, rr * r + c2) for rr in range(r)]))  # swap two columns
        gens.append([(v % r) * r + v // r for v in range(N)])                                                                   # transpose
    nlex = 0
    for p in gens:
        seq = []
        for k, (u, v) in enumerate(H):
            k2 = int(hid[p[u], p[v]])
            assert k2 >= 0
            if k2 != k: seq.append((k, k2))
        prev = None
        for t, (k, k2) in enumerate(seq):
            for hi in range(M0, r):
                for lo in range(M0, hi):
                    s.add_clause(([-prev] if prev else []) + [-var(k, hi), -var(k2, lo)])           # c(k) = hi > lo = c(k2) is forbidden while equal so far
            if t == len(seq) - 1: break
            eq = nxtv; nxtv += 1
            for c in range(M0, r):
                s.add_clause(([-prev] if prev else []) + [-var(k, c), -var(k2, c), eq])
            prev = eq
        nlex += 1
    log(f"lex-leader constraints added for {nlex} vertex permutations")
log("base clauses added; adding the balance clauses ...")
nadd = 0
for start in range(0, len(G), 100000):
    for row in G[start:start + 100000].tolist():
        ks = [k for k in row if k >= 0]
        for c in range(M0, r):
            s.add_clause([1 + k * F + (c - M0) for k in ks])
        nadd += 1
    if (start // 100000) % 20 == 0: log(f"{nadd} sets loaded")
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
                elif M0 >= 2 and cellcol[u] == cellcol[v]: c = 1
                else: c = 2
            else:
                k = int(hid[u, v]); c = next(cc for cc in range(M0, r) if var(k, cc) in model)
            M[u, v] = M[v, u] = c
    out = a.out or a.latin.replace(".txt", "_completed.npy")
    np.save(out, M)
    log("edges per colour:", [int((M == c).sum() // 2) for c in range(r)], "saved", out)
