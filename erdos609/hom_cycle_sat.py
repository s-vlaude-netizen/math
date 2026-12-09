"""Restricted search for the Erdős-Graham function: colourings of K_n with k colours in which EVERY colour class is a subgraph of a
blown-up odd cycle C_m, i.e. there are maps phi_c : V -> Z_m (c = 1..k) such that every pair {u,v} has a colour c with
phi_c(u) - phi_c(v) = +-1 (mod m).  A graph with such a map has no odd cycle shorter than m, so a solution is a k-colouring of K_n
without monochromatic odd cycles of length < m (hence L(k) >= m when n = 2^k + 1).  UNSAT only says that no colouring of this
special (homomorphic to C_m) form exists; it does not decide the general question.

usage: python hom_cycle_sat.py n k m [--solver NAME] [--out FILE] [--nosym]
"""
import sys, itertools, time, argparse
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("n", type=int); ap.add_argument("k", type=int); ap.add_argument("m", type=int)
ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default=None)
ap.add_argument("--nosym", action="store_true")
a = ap.parse_args()
n, k, m = a.n, a.k, a.m
cnt = 0
def new():
    global cnt; cnt += 1; return cnt
x = {(v, c, r): new() for v in range(n) for c in range(k) for r in range(m)}
clauses = []
for v in range(n):
    for c in range(k):
        clauses.append([x[v, c, r] for r in range(m)])
        for r1, r2 in itertools.combinations(range(m), 2):
            clauses.append([-x[v, c, r1], -x[v, c, r2]])
y = {}
for u, v in itertools.combinations(range(n), 2):
    for c in range(k):
        y[u, v, c] = new()
        for r in range(m):
            # y(u,v,c) and phi_c(u) = r  ->  phi_c(v) = r+1 or r-1
            clauses.append([-y[u, v, c], -x[u, c, r], x[v, c, (r + 1) % m], x[v, c, (r - 1) % m]])
    clauses.append([y[u, v, c] for c in range(k)])
if not a.nosym:
    for c in range(k):
        clauses.append([x[0, c, 0]])                      # rotation of each coordinate
    # reflection of each coordinate: vertex 1 is in 0..(m//2) side if it is at a different position than 0
    # (only valid: after fixing phi_c(0)=0, reflect so that phi_c(1) in {0..m//2})
    for c in range(k):
        for r in range(m // 2 + 1, m):
            clauses.append([-x[1, c, r]])
print(f"n={n} k={k} m={m}: {cnt} variables, {len(clauses)} clauses", flush=True)
t0 = time.time()
s = Solver(name=a.solver, bootstrap_with=clauses)
res = s.solve()
print(("SAT" if res else "UNSAT"), f"({time.time() - t0:.1f} s)", flush=True)
if res:
    mod = set(l for l in s.get_model() if l > 0)
    phi = [[next(r for r in range(m) if x[v, c, r] in mod) for c in range(k)] for v in range(n)]
    col = [[-1] * n for _ in range(n)]
    for u, v in itertools.combinations(range(n), 2):
        for c in range(k):
            d = (phi[u][c] - phi[v][c]) % m
            if d == 1 or d == m - 1:
                col[u][v] = col[v][u] = c; break
        assert col[u][v] >= 0
    print("phi (vertex: images in Z_m of the k coordinates):", phi)
    if a.out:
        with open(a.out, "w") as f:
            f.write(f"{n} {k}\n")
            for row in col: f.write(" ".join(str(max(z, 0)) for z in row) + "\n")
        print("colouring written to", a.out)
