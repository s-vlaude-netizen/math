"""Independent cross-check of cayley_balanced.c: does a balanced r-colouring of K_{r^2} exist that is a Cayley colouring of the given group?

SAT encoding over the inverse-closed classes {g, g^-1} of G minus {1}: variable x[class][colour], exactly one colour per class, and for every
(r+1)-set {1, a_1..a_r} containing the identity (vertex transitivity: every (r+1)-set is a left translate of one of these) and every colour c,
the clause "some pair of the set has a class coloured c".  No subgroup structure, no degree argument: this is the plain definition.
Colour symmetry is broken by value precedence.   usage: python cayley_sat.py table.txt r
"""
import itertools, sys, time
import numpy as np
from pysat.solvers import Cadical153

def main(path, r):
    with open(path) as f:
        tok = f.read().split()
    N = int(tok[0]); tab = np.array(tok[1:1 + N * N], dtype=np.int64).reshape(N, N)
    assert N == r * r
    inv = np.zeros(N, dtype=np.int64)
    for x in range(N):
        inv[x] = int(np.where(tab[x] == 0)[0][0])
    cls = -np.ones(N, dtype=np.int64); K = 0
    for x in range(1, N):
        if cls[x] < 0:
            cls[x] = K
            cls[inv[x]] = K
            K += 1
    # class of x^-1 y for all pairs
    qc = np.zeros((N, N), dtype=np.int64)
    for x in range(N):
        for y in range(N):
            qc[x, y] = cls[tab[inv[x], y]] if x != y else -1
    t0 = time.time()
    masks = set()
    combs = np.array(list(itertools.combinations(range(1, N), r)), dtype=np.int64)       # r-subsets of the non-identity elements
    pts = np.concatenate([np.zeros((len(combs), 1), dtype=np.int64), combs], axis=1)     # (r+1)-sets containing 0
    m = np.zeros(len(pts), dtype=np.int64)
    for i in range(r + 1):
        for j in range(i + 1, r + 1):
            m |= (1 << qc[pts[:, i], pts[:, j]])
    uniq = np.unique(m)
    print(f"N={N} r={r} classes={K}: {len(pts)} sets -> {len(uniq)} distinct class-masks ({time.time()-t0:.1f} s)", flush=True)
    var = lambda i, c: 1 + i * r + c
    s = Cadical153()
    for i in range(K):
        s.add_clause([var(i, c) for c in range(r)])
        for c1 in range(r):
            for c2 in range(c1 + 1, r):
                s.add_clause([-var(i, c1), -var(i, c2)])
    for i in range(K):                              # value precedence: colour c at class i needs colour c-1 at an earlier class
        for c in range(1, r):
            s.add_clause([-var(i, c)] + [var(j, c - 1) for j in range(i)])
    nclauses = 0
    for mk in uniq.tolist():
        members = [i for i in range(K) if mk >> i & 1]
        for c in range(r):
            s.add_clause([var(i, c) for i in members]); nclauses += 1
    print(f"{nclauses} colour clauses added ({time.time()-t0:.1f} s); solving ...", flush=True)
    res = s.solve()
    print("SAT" if res else "UNSAT", f"({time.time()-t0:.1f} s)")
    if res:
        model = set(l for l in s.get_model() if l > 0)
        col = {i: next(c for c in range(r) if var(i, c) in model) for i in range(K)}
        print("colours of classes:", col)
    return res

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
