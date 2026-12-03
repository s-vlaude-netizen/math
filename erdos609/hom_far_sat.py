"""Pullback version of the Erdős-Graham question for circular cliques, generalising hom_cycle_sat3.py (p = 9, D = {4, 5} is the pullback to the 9-cycle) (README.md, item 16).

Find n vectors in Z_p^k such that any two of them have a coordinate in which the difference lies in D = {d : j p/(2j+1) < d < (j+1) p/(2j+1)} (default j = 3: odd girth 9).
Colour the pair by such a coordinate: a sum of l <= 2j+1 (l odd) elements of D is not = 0 mod p, so every colour class has no odd closed walk of length <= 2j+1, i.e. odd girth >= 2j+3.
With n = 2^k + 1 a solution is a k-colouring of K_{2^k+1} with odd girth >= 2j+3 in every class, i.e. L(k) >= 2j+3; UNSAT only excludes this special form for this p.
(p = 9: D = {4, 5}, p = 11: {5, 6}, p = 13: {6, 7}, p = 16: {7, 8, 9}, p = 18: {8, 9, 10}, p = 20: {9, 10, 11}, p = 23: {10..13} for j = 3.)
Symmetry breaking (one consistent lex-leader order, row-major): row 0 = origin (translation), rows 1..n-1 strictly increasing (row permutations), first nonzero entry of every column <= p//2
(reflection r -> -r of one coordinate; D is symmetric), column c <= column c+1 (coordinate permutations).
usage: python hom_far_sat.py n k p [--j J] [--solver NAME] [--out FILE] [--nosym]"""
import sys, itertools, time, argparse
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("n", type=int); ap.add_argument("k", type=int); ap.add_argument("p", type=int)
ap.add_argument("--j", type=int, default=3); ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default=None); ap.add_argument("--nosym", action="store_true")
a = ap.parse_args()
n, k, m, j = a.n, a.k, a.p, a.j
D = [d for d in range(1, m) if j * m < d * (2 * j + 1) < (j + 1) * m]
assert D and all((m - d) in D for d in D)
cnt = 0
def new():
    global cnt; cnt += 1; return cnt
X = {(v, c, r): new() for v in range(1, n) for c in range(k) for r in range(m)}
cl = []
for v in range(1, n):
    for c in range(k):
        cl.append([X[v, c, r] for r in range(m)])
        for r1, r2 in itertools.combinations(range(m), 2): cl.append([-X[v, c, r1], -X[v, c, r2]])
for v in range(1, n):                                    # pair (origin, v): some coordinate has label in D
    ys = []
    for c in range(k):
        y = new(); ys.append(y)
        cl.append([-y] + [X[v, c, d] for d in D])
    cl.append(ys)
for u, v in itertools.combinations(range(1, n), 2):
    ys = []
    for c in range(k):
        y = new(); ys.append(y)
        for r in range(m):
            cl.append([-y, -X[u, c, r]] + [X[v, c, (r + d) % m] for d in D])
    cl.append(ys)
def lex_less_eq(seq_a, seq_b, strict=False):
    """seq_a <=lex seq_b, both lists of one-hot rows (lists of m literals); strict: not all equal."""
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
    for c in range(k - 1):
        lex_less_eq([[X[v, c, r] for r in range(m)] for v in range(1, n)], [[X[v, c + 1, r] for r in range(m)] for v in range(1, n)])
print(f"n={n} k={k} p={m} j={j} D={D}: {cnt} variables, {len(cl)} clauses", flush=True)
t0 = time.time()
s = Solver(name=a.solver, bootstrap_with=cl)
res = s.solve()
print(("SAT" if res else "UNSAT"), f"({time.time() - t0:.1f} s)", flush=True)
if res:
    mod = set(l for l in s.get_model() if l > 0)
    phi = [[0] * k] + [[next(r for r in range(m) if X[v, c, r] in mod) for c in range(k)] for v in range(1, n)]
    ok = all(any(((phi[u][c] - phi[v][c]) % m) in D for c in range(k)) for u, v in itertools.combinations(range(n), 2))
    print("vectors:", phi)
    print("independent re-check of the pairwise condition:", ok)
    if a.out:
        with open(a.out, "w") as f:
            f.write(f"# {n} vectors in Z_{m}^{k}, any two differ by an element of D = {D} in some coordinate (j = {j})\n")
            for q in phi: f.write(" ".join(map(str, q)) + "\n")
