"""Balanced r-colourings of K_{r^2} invariant under a semiregular group Gamma of order m (t = r^2 / m vertex orbits, each a regular Gamma-orbit).

Vertices (a, i), a in Gamma, i in 0..t-1; Gamma acts by left multiplication on a.  The colour of {(a,i),(b,j)} depends only on its Gamma-orbit:
  i < j : (i, j, a^-1 b);   i = j : (i, {g, g^-1}) with g = a^-1 b.
SAT: one colour per orbit-class; for every (r+1)-set of vertices (up to translation: sets whose lowest orbit i0 contains the point (1, i0)) and every
colour, some pair of the set lies in a class of that colour.  Colour symmetry is broken by value precedence.   m = r^2 is the Cayley case.
usage: python semireg_sat.py group_table.txt r [--cube N] [--time SEC]
"""
import itertools, sys, time, argparse
import numpy as np
from pysat.solvers import Cadical153

def load(path):
    tok = open(path).read().split()
    m = int(tok[0]); tab = np.array(tok[1:1 + m * m], dtype=np.int64).reshape(m, m)
    inv = np.array([int(np.where(tab[x] == 0)[0][0]) for x in range(m)])
    return m, tab, inv

def build(path, r):
    m, tab, inv = load(path)
    N = r * r
    assert N % m == 0, "group order must divide r^2"
    t = N // m
    key = {}
    def kid(k):
        if k not in key: key[k] = len(key)
        return key[k]
    qc = -np.ones((N, N), dtype=np.int64)
    for p in range(N):
        a, i = p % m, p // m
        for q in range(N):
            if p == q: continue
            b, j = q % m, q // m
            if i < j: qc[p, q] = kid((i, j, int(tab[inv[a], b])))
            elif i > j: qc[p, q] = kid((j, i, int(tab[inv[b], a])))
            else:
                g = int(tab[inv[a], b]); qc[p, q] = kid((i, min(g, int(inv[g])), max(g, int(inv[g]))))
    K = len(key)
    return m, t, N, K, qc

def masks(m, t, N, K, qc, r):
    nb = (K + 7) // 8
    out = set()
    chunk = 300000
    for i0 in range(t):
        base = i0 * m
        allowed = [p for p in range(base + 1, N)]            # points of orbits >= i0 other than the base point (the base orbit's other points too)
        it = itertools.combinations(allowed, r)
        while True:
            block = list(itertools.islice(it, chunk))
            if not block: break
            sets = np.array(block, dtype=np.int64)
            pts = np.concatenate([np.full((len(sets), 1), base, dtype=np.int64), sets], axis=1)
            B = np.zeros((len(pts), K), dtype=bool)
            ar = np.arange(len(pts))
            for x in range(r + 1):
                for y in range(x + 1, r + 1):
                    B[ar, qc[pts[:, x], pts[:, y]]] = True
            P = np.packbits(B, axis=1)
            u = np.unique(np.ascontiguousarray(P).view(np.dtype((np.void, nb))))
            out.update(bytes(v) for v in u)
    return out, nb

def minimal(maskset, K, nb):
    """drop masks that contain another mask (their clauses are implied); done by size classes"""
    arr = np.array([np.frombuffer(b, dtype=np.uint8) for b in maskset])
    bits = np.unpackbits(arr, axis=1)[:, :K].astype(bool)
    return bits

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("group"); ap.add_argument("r", type=int); ap.add_argument("--dimacs", default=None)
    a = ap.parse_args()
    r = a.r
    t0 = time.time()
    m, t, N, K, qc = build(a.group, r)
    ms, nb = masks(m, t, N, K, qc, r)
    bits = minimal(ms, K, nb)
    print(f"{a.group}: m={m} t={t} N={N} classes={K}: {len(bits)} distinct class-masks ({time.time()-t0:.1f} s)", flush=True)
    var = lambda i, c: 1 + i * r + c
    s = Cadical153()
    clauses = []
    for i in range(K):
        clauses.append([var(i, c) for c in range(r)])
        for c1 in range(r):
            for c2 in range(c1 + 1, r):
                clauses.append([-var(i, c1), -var(i, c2)])
    for i in range(K):
        for c in range(1, r):
            clauses.append([-var(i, c)] + [var(j, c - 1) for j in range(i)])
    for row in bits:
        mem = np.flatnonzero(row).tolist()
        for c in range(r):
            clauses.append([var(i, c) for i in mem])
    print(f"{len(clauses)} clauses ({time.time()-t0:.1f} s)", flush=True)
    if a.dimacs:
        with open(a.dimacs, "w") as f:
            f.write(f"p cnf {K*r} {len(clauses)}\n")
            for cl in clauses: f.write(" ".join(map(str, cl)) + " 0\n")
        print("written", a.dimacs); return
    for cl in clauses: s.add_clause(cl)
    res = s.solve()
    print("SAT" if res else "UNSAT", f"({time.time()-t0:.1f} s)", flush=True)
    if res:
        model = set(l for l in s.get_model() if l > 0)
        col = [next(c for c in range(r) if var(i, c) in model) for i in range(K)]
        print("colours of classes:", col)
        # expand to the full colouring and verify independently
        colour = np.zeros((N, N), dtype=np.int64) - 1
        for p in range(N):
            for q in range(N):
                if p != q: colour[p, q] = col[qc[p, q]]
        np.save(a.group.replace("/", "_") + f"_r{r}_colouring.npy", colour)
        print("colouring saved; verify with verify_balanced.py")
    return res

main()
