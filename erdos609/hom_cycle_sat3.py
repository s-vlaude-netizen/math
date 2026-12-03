"""Pullback version of the Erdős-Graham question with full symmetry breaking (improves hom_cycle_sat.py).

Find n vectors in Z_m^k (k coordinates, each coordinate is a homomorphism of the colour class to the odd cycle C_m) such that any two distinct vectors differ by +-1
(mod m) in at least one coordinate.  Such a set is a k-colouring of K_n (colour = a coordinate where the labels are adjacent) whose classes all map to C_m, so no colour class
has an odd cycle shorter than m; with n = 2^k + 1 this gives L(k) >= m.  (For m = 9, k = 4, n = 17 see README.md, items 6 and 12; UNSAT there only decides the pullback special case.)

Symmetries (all used as lex-leader constraints for the lexicographically least matrix M of an orbit; rows = vectors 1..n-1, row 0 is the origin by translation):
  permutations of the rows 1..n-1 (adjacent row swaps: rows strictly increasing), permutations of the k coordinates (adjacent column swaps),
  reflections r -> -r of a single coordinate (first nonzero entry of every column is <= m // 2).
usage: python hom_cycle_sat3.py n k m [--solver NAME] [--out FILE] [--surj] [--card]
  --card (needs --surj, n = 2^k + 1): cardinality constraints from the edge bound: every coordinate covers at most n-1+floor((n-m+2)^2/4) pairs (non-bipartite pullback with odd girth >= m,
  Caccetta-Jia; 41 for n = 17, m = 9), and coordinate 0 covers at least ceil(C(n,2)/k) pairs (some coordinate does; the column symmetry is then only broken among columns 1..k-1).
  --surj: additionally require every label of Z_m to occur in every coordinate (valid for n = 2^k + 1 when all colour classes must be non-bipartite, i.e. when L(j) < m is known for j < k)."""
import sys, itertools, time, argparse
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("n", type=int); ap.add_argument("k", type=int); ap.add_argument("m", type=int)
ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default=None); ap.add_argument("--surj", action="store_true")
ap.add_argument("--nosym", action="store_true"); ap.add_argument("--card", action="store_true")
a = ap.parse_args()
n, k, m = a.n, a.k, a.m
cnt = 0
def new():
    global cnt; cnt += 1; return cnt
X = {(v, c, r): new() for v in range(1, n) for c in range(k) for r in range(m)}
cl = []
for v in range(1, n):
    for c in range(k):
        cl.append([X[v, c, r] for r in range(m)])
        for r1, r2 in itertools.combinations(range(m), 2): cl.append([-X[v, c, r1], -X[v, c, r2]])
adjlab = lambda r: ((r + 1) % m, (r - 1) % m)
A = {}                                                  # A[u,v,c] <=> labels of u, v adjacent (differ by +-1) in coordinate c
for v in range(1, n):                                   # pair (origin, v)
    ys = []
    for c in range(k):
        y = new(); A[0, v, c] = y; ys.append(y)
        cl.append([-y, X[v, c, 1], X[v, c, m - 1]]); cl.append([-X[v, c, 1], y]); cl.append([-X[v, c, m - 1], y])
    cl.append(ys)
for u, v in itertools.combinations(range(1, n), 2):
    ys = []
    for c in range(k):
        y = new(); A[u, v, c] = y; ys.append(y)
        for r in range(m):
            cl.append([-y, -X[u, c, r], X[v, c, (r + 1) % m], X[v, c, (r - 1) % m]])
            cl.append([-X[u, c, r], -X[v, c, (r + 1) % m], y]); cl.append([-X[u, c, r], -X[v, c, (r - 1) % m], y])
    cl.append(ys)
def lex_less_eq(seq_a, seq_b, strict=False):
    """seq_a <=lex seq_b where seq_a, seq_b are lists of one-hot rows (lists of m literals, value r at index r).  strict: not all equal."""
    global cnt
    prev = None
    for t, (A, B) in enumerate(zip(seq_a, seq_b)):
        for hi in range(m):
            for lo in range(hi):
                cl.append(([-prev] if prev else []) + [-A[hi], -B[lo]])
        last = (t == len(seq_a) - 1)
        if last and not strict: break
        eq = new()
        for r in range(m):
            cl.append(([-prev] if prev else []) + [-A[r], -B[r], eq])
        prev = eq
    if strict: cl.append([-prev])
if not a.nosym:
    row = lambda v: [[X[v, c, r] for r in range(m)] for c in range(k)]
    for v in range(1, n - 1): lex_less_eq(row(v), row(v + 1), strict=True)
    for c in range(k):
        for v in range(1, n):
            for r in range(m // 2 + 1, m):
                cl.append([-X[v, c, r]] + [-X[u, c, 0] for u in range(1, v)])
    for c in range(1 if a.card else 0, k - 1):          # swap of columns c, c+1: M <= M'
        seqA = []; seqB = []
        for v in range(1, n):
            seqA.append([X[v, c, r] for r in range(m)]); seqB.append([X[v, c + 1, r] for r in range(m)])
        lex_less_eq(seqA, seqB)
if a.surj:
    for c in range(k):
        for r in range(1, m):                           # label 0 occurs at the origin (row 0) already
            cl.append([X[v, c, r] for v in range(1, n)])
if a.card:
    assert a.surj and n == 2 ** k + 1
    from pysat.card import CardEnc, EncType
    cap = n - 1 + (n - m + 2) ** 2 // 4
    lo = -(-(n * (n - 1) // 2) // k)
    for c in range(k):
        lits = [A[key] for key in A if key[2] == c]
        enc = CardEnc.atmost(lits=lits, bound=cap, top_id=cnt, encoding=EncType.seqcounter)
        cl.extend(enc.clauses); cnt = max(cnt, enc.nv)
    lits = [A[key] for key in A if key[2] == 0]
    enc = CardEnc.atleast(lits=lits, bound=lo, top_id=cnt, encoding=EncType.seqcounter)
    cl.extend(enc.clauses); cnt = max(cnt, enc.nv)
    print(f"cardinality: every coordinate covers <= {cap} pairs, coordinate 0 covers >= {lo} pairs", flush=True)
print(f"n={n} k={k} m={m}: {cnt} variables, {len(cl)} clauses", flush=True)
t0 = time.time()
s = Solver(name=a.solver, bootstrap_with=cl)
res = s.solve()
print(("SAT" if res else "UNSAT"), f"({time.time() - t0:.1f} s)", flush=True)
if res:
    mod = set(l for l in s.get_model() if l > 0)
    phi = [[0] * k] + [[next(r for r in range(m) if X[v, c, r] in mod) for c in range(k)] for v in range(1, n)]
    ok = all(any(((phi[u][c] - phi[v][c]) % m) in (1, m - 1) for c in range(k)) for u, v in itertools.combinations(range(n), 2))
    print("vectors:", phi)
    print("independent re-check of the pairwise condition:", ok)
    if a.out:
        with open(a.out, "w") as f:
            f.write(f"# {n} vectors in Z_{m}^{k}, any two differ by +-1 in some coordinate\n")
            for p in phi: f.write(" ".join(map(str, p)) + "\n")
