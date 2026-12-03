"""Erdős 609, k = 4, L = 7: decide "is there a 4-colouring of K_17 with no monochromatic odd cycle of length <= 7?" by splitting on structure.

Fact used (see README.md, "k = 4: L(4) is 7 or 9"): in such a colouring every colour class is non-bipartite (pigeonhole lemma) and at least one class has shortest odd
cycle of length exactly 9 (four classes with shortest odd cycle >= 11 have at most 4 * 32 = 128 < 136 edges; the bound 32 is SAT-verified, `edgebound.py 17 11 33`).
A shortest odd cycle is induced.  Hence WLOG (relabel vertices and colours) vertices 0..8 form an induced 9-cycle 0-1-...-8-0 in colour 0:
the 9 cycle edges have colour 0, the 27 chords {i,j} (cyclically non-adjacent) have colours 1..3.
The remaining symmetry (permutations of the 8 vertices 9..16, the dihedral group of the 9-cycle, permutations of the colours 1..3) is broken with lex-leader
constraints: for each such symmetry s the matrix (upper triangle in row-major order) must be <=lex its image.  All these conditions hold for the lexicographically least matrix of the orbit
under this group, so they are sound together.  Optional --implied clauses: pigeonhole consequences of L(1)=3, L(2)=5, L(3)=5 (see oddcycle_walk.py).

SAT  => 4-colouring of K_17 with odd girth >= 9 in every colour (L(4) >= 9), written to --out (check with verify_colouring.py).
UNSAT => L(4) = 7 (given L(3) = 5, the edge bound and solver correctness; no proof certificate).
--min0 34 (k = 4, N = 17, L = 7 only): colour 0 may be chosen to be a largest class; a largest class has >= 136/4 = 34 edges, hence (edge bound 32 for shortest odd cycle >= 11) shortest odd cycle exactly 9,
hence an induced 9-cycle; so the case split stays exhaustive when colour 0 is additionally required to have >= 34 edges (the lex-leader symmetries fix colour 0, so they remain sound).
usage: python oddcycle_c9.py [--solver cadical153] [--implied] [--cap 41] [--min0 34] [--out file] [--k 4 --n 17 --L 7 --cyc 9] [--nosym]
"""
import argparse, itertools, time
from pysat.solvers import Solver
ap = argparse.ArgumentParser()
ap.add_argument("--k", type=int, default=4); ap.add_argument("--n", type=int, default=17); ap.add_argument("--L", type=int, default=7)
ap.add_argument("--cyc", type=int, default=9); ap.add_argument("--solver", default="cadical153")
ap.add_argument("--out", default=None); ap.add_argument("--implied", action="store_true"); ap.add_argument("--cap", type=int, default=None); ap.add_argument("--nosym", action="store_true")
ap.add_argument("--min0", type=int, default=None, help="colour 0 (the class with the fixed induced cycle) has at least this many edges; valid with 34 for k=4, N=17: colour 0 may be taken to be the largest class")
a = ap.parse_args()
k, N, L, C = a.k, a.n, a.L, a.cyc
t0 = time.time()
eid = {}
for u, v in itertools.combinations(range(N), 2): eid[(u, v)] = len(eid)
cells = list(eid)                                   # upper triangle in row-major order
def x(u, v, c):
    if u > v: u, v = v, u
    return 1 + eid[(u, v)] * k + c
nxt = len(eid) * k + 1
W = {}
def w(c, l, u, v):
    global nxt
    key = (c, l, u, v) if u <= v else (c, l, v, u)
    if key not in W:
        W[key] = nxt; nxt += 1
    return W[key]
cl = []
for (u, v) in eid:
    cl.append([x(u, v, c) for c in range(k)])
    for c1 in range(k):
        for c2 in range(c1 + 1, k): cl.append([-x(u, v, c1), -x(u, v, c2)])
for c in range(k):
    for (u, v) in eid: cl.append([-x(u, v, c), w(c, 1, u, v)])
    for l in range(1, L):
        for u in range(N):
            for v in range(N):
                for t in range(N):
                    if t == v: continue
                    cl.append([-w(c, l, u, v) if u != v else -w(c, l, u, u), -x(v, t, c), w(c, l + 1, u, t)])
    for l in range(3, L + 1, 2):
        for u in range(N): cl.append([-w(c, l, u, u)])
# the induced cycle 0..C-1 in colour 0
for i in range(C):
    for j in range(i + 1, C):
        if j == i + 1 or (i == 0 and j == C - 1): cl.append([x(i, j, 0)])
        else: cl.append([-x(i, j, 0)])
if a.implied:
    KNOWN = {1: 3, 2: 5, 3: 5}
    for j in range(1, k):
        if j in KNOWN and KNOWN[j] <= L and 2 ** j + 1 < N:
            for S in itertools.combinations(range(N), 2 ** j + 1):
                pairs = list(itertools.combinations(S, 2))
                for J in itertools.combinations(range(k), j):
                    rest = [c for c in range(k) if c not in J]
                    cl.append([x(u, v, c) for (u, v) in pairs for c in rest])
def lex_leader(sigma, pi):
    """x <=lex image of x under the vertex permutation sigma and colour permutation pi (cells in row-major order)."""
    global nxt
    inv_pi = [0] * k
    for c in range(k): inv_pi[pi[c]] = c
    prev = None
    for t, (u, v) in enumerate(cells):
        su, sv = sigma[u], sigma[v]
        if (min(su, sv), max(su, sv)) == (u, v) and pi == list(range(k)):
            continue                                      # same cell, same colours: always equal
        for hi in range(k):
            for lo in range(hi):
                # left colour hi > right colour lo is forbidden while equal so far; right colour lo at cell t means x(sigma t) has colour inv_pi[lo]
                cl.append(([-prev] if prev else []) + [-x(u, v, hi), -x(su, sv, inv_pi[lo])])
        eq = nxt; nxt += 1
        for c in range(k):
            cl.append(([-prev] if prev else []) + [-x(u, v, c), -x(su, sv, inv_pi[c]), eq])
        prev = eq
if a.cap is not None:
    from pysat.card import CardEnc, EncType
    for c in range(k):
        enc = CardEnc.atmost(lits=[x(u, v, c) for (u, v) in eid], bound=a.cap, top_id=nxt, encoding=EncType.seqcounter)
        cl.extend(enc.clauses); nxt = max(nxt, enc.nv + 1)
    print("class size cap:", a.cap, flush=True)
if a.min0 is not None:
    from pysat.card import CardEnc, EncType
    enc = CardEnc.atleast(lits=[x(u, v, 0) for (u, v) in eid], bound=a.min0, top_id=nxt, encoding=EncType.seqcounter)
    cl.extend(enc.clauses); nxt = max(nxt, enc.nv + 1)
    print("colour 0 has at least", a.min0, "edges", flush=True)
if not a.nosym:
    ident_v = list(range(N)); ident_c = list(range(k))
    outside = list(range(C, N))
    for i, j in itertools.combinations(outside, 2):
        s = ident_v[:]; s[i], s[j] = j, i
        lex_leader(s, ident_c)
    rot = ident_v[:]
    for i in range(C): rot[i] = (i + 1) % C
    lex_leader(rot, ident_c)
    refl = ident_v[:]
    for i in range(C): refl[i] = (-i) % C
    lex_leader(refl, ident_c)
    for c in range(1, k - 1):
        pc = ident_c[:]; pc[c], pc[c + 1] = c + 1, c
        lex_leader(ident_v, pc)
print(f"k={k} N={N} L={L} cycle {C}: {nxt-1} variables, {len(cl)} clauses ({time.time()-t0:.1f} s)", flush=True)
s = Solver(name=a.solver, bootstrap_with=cl)
res = s.solve()
print(("SAT" if res else "UNSAT"), f"({time.time()-t0:.1f} s)", flush=True)
if res:
    m = set(v for v in s.get_model() if v > 0)
    col = [[-1] * N for _ in range(N)]
    for (u, v), e in eid.items():
        for c in range(k):
            if x(u, v, c) in m: col[u][v] = col[v][u] = c
    out = a.out or f"c9_k{k}_N{N}_L{L}.txt"
    with open(out, "w") as f:
        for i in range(N): f.write("".join("." if i == j else str(col[i][j]) for j in range(N)) + "\n")
    print("colouring written to", out, "(check with verify_colouring.py)")
