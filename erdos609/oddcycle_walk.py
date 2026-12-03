"""Erdos 609: is there a k-colouring of K_N (default N = 2^k + 1) with no monochromatic odd cycle of length <= L?   (compact "walk" encoding)

Per colour c: Boolean W[c][l][u][v] = "there is a walk of length exactly l from u to v using only edges of colour c" for l = 1..L-1 (only the implication
direction is encoded: edge => W1, W_l(u,v) and edge(v,w) => W_{l+1}(u,w)).  Forbidding W_l(u,u) for every odd l <= L removes exactly the colourings with a
monochromatic closed walk of odd length <= L, i.e. with a monochromatic odd cycle of length <= L.  About 2 * L * N^3 * k ternary clauses instead of all cycles.
Symmetry breaking at vertex 0: colour(0,i) is non-decreasing in i and starts at 0 and increases by at most 1 per step (relabel vertices 1..N-1 and colours).
usage: python oddcycle_walk.py k L [--n N] [--solver cadical153] [--out file] [--nosym]
"""
import argparse, itertools, sys, time
from pysat.solvers import Solver
ap = argparse.ArgumentParser()
ap.add_argument("k", type=int); ap.add_argument("L", type=int)
ap.add_argument("--n", type=int, default=None); ap.add_argument("--solver", default="cadical153")
ap.add_argument("--out", default=None); ap.add_argument("--nosym", action="store_true")
ap.add_argument("--sbl", action="store_true", help="add the lex-leader constraints for all vertex transpositions: row i <=lex row j (columns other than i, j), i < j")
ap.add_argument("--cap", type=int, default=None, help="each colour class has at most CAP edges (valid when the extremal number for non-bipartite graphs with odd girth >= L+2 on N vertices is <= CAP and, by the pigeonhole lemma, all classes are non-bipartite: 41 for k=4, L=7)")
ap.add_argument("--implied", action="store_true", help="add the pigeonhole consequences of the known values L(1)=3, L(2)=5, L(3)=5 (see below)")
a = ap.parse_args()
k, L = a.k, a.L
N = a.n if a.n else 2 ** k + 1
t0 = time.time()
eid = {}
for u, v in itertools.combinations(range(N), 2): eid[(u, v)] = len(eid)
def x(u, v, c):
    if u > v: u, v = v, u
    return 1 + eid[(u, v)] * k + c
nxt = len(eid) * k + 1
W = {}
def w(c, l, u, v):
    global nxt
    key = (c, l, u, v) if u <= v else (c, l, v, u)          # walks are reversible: W_l(u,v) = W_l(v,u)
    if key not in W:
        W[key] = nxt; nxt += 1
    return W[key]
cl = []
for (u, v) in eid:
    cl.append([x(u, v, c) for c in range(k)])
    for c1 in range(k):
        for c2 in range(c1 + 1, k): cl.append([-x(u, v, c1), -x(u, v, c2)])
for c in range(k):
    for (u, v) in eid:
        cl.append([-x(u, v, c), w(c, 1, u, v)])
    for l in range(1, L):
        for u in range(N):
            for v in range(N):
                if v == u and l % 2 == 0 and False: continue
                for t in range(N):
                    if t == v: continue
                    # walk u..v of length l, edge v-t of colour c  =>  walk u..t of length l+1
                    cl.append([-w(c, l, u, v) if u != v else -w(c, l, u, u), -x(v, t, c), w(c, l + 1, u, t)])
    for l in range(3, L + 1, 2):
        for u in range(N):
            cl.append([-w(c, l, u, u)])
if a.implied:
    # Implied clauses.  If every j-colouring of K_{2^j+1} has a monochromatic odd cycle of length <= L(j) (known: L(1)=3, L(2)=5, L(3)=5, the last two by SAT)
    # and L(j) <= L, then in a colouring without monochromatic odd cycles of length <= L no set S of 2^j+1 vertices can have all its pairs coloured with only j colours.
    # (These are what a pigeonhole argument gives: a bipartite colour class splits the vertex set into two sides, ...; CDCL solvers find such arguments hard.)
    KNOWN = {1: 3, 2: 5, 3: 5}
    nimp = 0
    for j in range(1, k):
        if j in KNOWN and KNOWN[j] <= L and 2 ** j + 1 < N:
            for S in itertools.combinations(range(N), 2 ** j + 1):
                pairs = list(itertools.combinations(S, 2))
                for J in itertools.combinations(range(k), j):
                    rest = [c for c in range(k) if c not in J]
                    cl.append([x(u, v, c) for (u, v) in pairs for c in rest]); nimp += 1
    print("implied clauses:", nimp, flush=True)
if a.cap is not None:
    from pysat.card import CardEnc, EncType
    for c in range(k):
        enc = CardEnc.atmost(lits=[x(u, v, c) for (u, v) in eid], bound=a.cap, top_id=nxt, encoding=EncType.seqcounter)
        cl.extend(enc.clauses); nxt = max(nxt, enc.nv + 1)
    print("class size cap:", a.cap, flush=True)
if not a.nosym:
    # colour(0,i) non-decreasing, c(0,1) = 0, step <= 1
    cl.append([x(0, 1, 0)])
    for i in range(1, N - 1):
        for c in range(k):
            # colour(0,i+1) in {colour(0,i), colour(0,i)+1}
            cl.append([-x(0, i, c), x(0, i + 1, c)] + ([x(0, i + 1, c + 1)] if c + 1 < k else []))
if a.sbl:
    # sb_l(i, j) for every pair i < j (Codish-Miller-Prosser-Stuckey): the colour rows of i and j, over the columns other than i and j, are lexicographically ordered.
    # Sound together with the vertex-0 / colour normalisation above (all are consequences of "the matrix is lexicographically least in its orbit under S_N x S_k").
    for i in range(N):
        for j in range(i + 1, N):
            ys = [y for y in range(N) if y != i and y != j]
            prev = None                                   # eq variable "equal on all earlier positions" (None = true)
            for t, y in enumerate(ys):
                for hi in range(k):
                    for lo in range(hi):
                        cl.append(([-prev] if prev else []) + [-x(i, y, hi), -x(j, y, lo)])        # e_i(y) = hi > lo = e_j(y) is forbidden while equal so far
                if t == len(ys) - 1: break
                eq = nxt; nxt += 1
                for c in range(k):
                    cl.append(([-prev] if prev else []) + [-x(i, y, c), -x(j, y, c), eq])
                prev = eq
print(f"k={k} N={N} L={L}: {nxt-1} variables, {len(cl)} clauses ({time.time()-t0:.1f} s)", flush=True)
s = Solver(name=a.solver, bootstrap_with=cl)
res = s.solve()
print(("SAT" if res else "UNSAT"), f"({time.time()-t0:.1f} s)", flush=True)
if res:
    m = set(v for v in s.get_model() if v > 0)
    col = [[-1] * N for _ in range(N)]
    for (u, v), e in eid.items():
        for c in range(k):
            if x(u, v, c) in m: col[u][v] = col[v][u] = c
    out = a.out or f"walk_k{k}_N{N}_L{L}.txt"
    with open(out, "w") as f:
        for i in range(N): f.write("".join("." if i == j else str(col[i][j]) for j in range(N)) + "\n")
    print("colouring written to", out, "(check with verify_colouring.py)")
