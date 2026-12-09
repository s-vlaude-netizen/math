"""Erdős 609 with a prescribed automorphism: colourings of K_N (k colours) with no monochromatic odd cycle of length <= L that are invariant under a cyclic group <sigma>,
sigma = permutation of the N vertices with the given cycle type (e.g. --cycles 16,1 or 8,8,1).  Edge colours are per orbit of vertex pairs under <sigma>.
SAT => such a colouring exists (written to --out, check with verify_colouring.py).  UNSAT => none is invariant under this sigma.
usage: python oddcycle_sym.py --cycles 16,1 [--k 4 --L 7] [--solver cadical153] [--out file]
"""
import argparse, itertools, time
from pysat.solvers import Solver
ap = argparse.ArgumentParser()
ap.add_argument("--cycles", required=True); ap.add_argument("--k", type=int, default=4); ap.add_argument("--L", type=int, default=7)
ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default=None)
ap.add_argument("--perm", default=None, help="colour permutation pi (list, e.g. 1,2,3,0): colour(sigma u, sigma v) = pi(colour(u, v)); default identity")
a = ap.parse_args()
k, L = a.k, a.L
lens = [int(t) for t in a.cycles.split(",")]
N = sum(lens)
sigma = [0] * N; pos = 0
for ln in lens:
    for i in range(ln): sigma[pos + i] = pos + (i + 1) % ln
    pos += ln
orb = {}; norb = 0
for (u, v) in itertools.combinations(range(N), 2):
    if (u, v) in orb: continue
    a_, b_ = u, v
    while True:
        key = (min(a_, b_), max(a_, b_))
        if key in orb: break
        orb[key] = norb
        a_, b_ = sigma[a_], sigma[b_]
    norb += 1
def x(u, v, c):
    if u > v: u, v = v, u
    return 1 + orb[(u, v)] * k + c
nxt = norb * k + 1
W = {}
def w(c, l, u, v):
    global nxt
    key = (c, l, u, v) if u <= v else (c, l, v, u)
    if key not in W: W[key] = nxt; nxt += 1
    return W[key]
cl = set()
def add(c): cl.add(tuple(c))
for o in range(norb):
    add([1 + o * k + c for c in range(k)])
    for c1 in range(k):
        for c2 in range(c1 + 1, k): add([-(1 + o * k + c1), -(1 + o * k + c2)])
for c in range(k):
    for (u, v) in itertools.combinations(range(N), 2): add([-x(u, v, c), w(c, 1, u, v)])
    for l in range(1, L):
        for u in range(N):
            for v in range(N):
                for t in range(N):
                    if t == v: continue
                    add([-w(c, l, u, v) if u != v else -w(c, l, u, u), -x(v, t, c), w(c, l + 1, u, t)])
    for l in range(3, L + 1, 2):
        for u in range(N): add([-w(c, l, u, u)])
pi = [int(t) for t in a.perm.split(",")] if a.perm else list(range(k))
assert sorted(pi) == list(range(k))
for (u, v) in itertools.combinations(range(N), 2):
    for c in range(k):
        add([-x(u, v, c), x(sigma[u], sigma[v], pi[c])])      # colour(sigma u, sigma v) = pi(colour(u, v))
# colour symmetry (only when pi is the identity): orbit 0 gets colour 0
if pi == list(range(k)): add([x(0, 1, 0)])
t0 = time.time()
s = Solver(name=a.solver, bootstrap_with=[list(c) for c in cl])
res = s.solve()
print(f"cycles {a.cycles} perm {a.perm} (N={N}, {norb} pair orbits), k={k}, L={L}: {'SAT' if res else 'UNSAT'} ({time.time()-t0:.1f} s)", flush=True)
if res:
    m = set(v for v in s.get_model() if v > 0)
    col = [[-1] * N for _ in range(N)]
    for (u, v) in itertools.combinations(range(N), 2):
        for c in range(k):
            if x(u, v, c) in m: col[u][v] = col[v][u] = c
    out = a.out or f"sym_{a.cycles.replace(',', '_')}_L{L}.txt"
    with open(out, "w") as f:
        for i in range(N): f.write("".join("." if i == j else str(col[i][j]) for j in range(N)) + "\n")
    print("colouring written to", out)
