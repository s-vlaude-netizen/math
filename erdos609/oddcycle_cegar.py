"""Erdos problem 609 / Erdos-Graham: L(k) = max over k-colourings of K_{2^k+1} of the shortest monochromatic odd cycle.
Lazy (CEGAR) SAT search for a k-colouring of K_N with no monochromatic odd cycle of length <= L.
usage: python oddcycle_cegar.py k L [--n N] [--seed S] [--init C]   (C: odd cycle lengths <= C are added eagerly, default 5)"""
import argparse, itertools, random, sys, time
from pysat.solvers import Solver
ap = argparse.ArgumentParser()
ap.add_argument("k", type=int); ap.add_argument("L", type=int)
ap.add_argument("--n", type=int, default=None); ap.add_argument("--init", type=int, default=5)
ap.add_argument("--cap", type=int, default=30000, help="max cycles added per iteration"); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--solver", default="cadical153")
a = ap.parse_args()
random.seed(a.seed)
k, L = a.k, a.L
N = a.n if a.n else 2 ** k + 1
V = range(N)
eid = {}
for u, v in itertools.combinations(V, 2):
    eid[(u, v)] = len(eid)
def var(u, v, c):
    if u > v: u, v = v, u
    return 1 + eid[(u, v)] * k + c
cl = []
for (u, v) in eid:
    cl.append([var(u, v, c) for c in range(k)])
    for c1 in range(k):
        for c2 in range(c1 + 1, k):
            cl.append([-var(u, v, c1), -var(u, v, c2)])
def add_cycle(cyc, out):
    l = len(cyc)
    for c in range(k):
        out.append([-var(cyc[i], cyc[(i + 1) % l], c) for i in range(l)])
for l in range(3, min(a.init, L) + 1, 2):
    for S in itertools.combinations(V, l):
        first = S[0]
        for perm in itertools.permutations(S[1:]):
            if perm[0] > perm[-1]: continue
            add_cycle((first,) + perm, cl)
cl.append([var(0, 1, 0)])
print(f"k={k} N={N} L={L}: {len(eid)*k} vars, {len(cl)} initial clauses", flush=True)

def short_odd_cycles(adj, L, cap):
    """all odd cycles of length <= L in the graph with bitmask adjacency adj (list of ints), each once, as vertex tuples"""
    res = []
    n = len(adj)
    def dfs(path, mask):
        if len(res) >= cap: return
        v = path[-1]; s = path[0]; l = len(path)
        nb = adj[v]
        if l >= 3 and (l & 1) and (nb >> s) & 1 and path[1] < v:
            res.append(tuple(path))
        if l >= L: return
        cand = nb & ~mask & ~((1 << (s + 1)) - 1)       # only vertices > s
        while cand:
            w = (cand & -cand).bit_length() - 1; cand &= cand - 1
            path.append(w); dfs(path, mask | (1 << w)); path.pop()
    for s in range(n):
        dfs([s], 1 << s)
        if len(res) >= cap: break
    return res

t0 = time.time(); it = 0; total_added = 0
with Solver(name=a.solver, bootstrap_with=cl) as s:
    while True:
        it += 1
        if not s.solve():
            print(f"UNSAT after {it} iterations, {total_added} lazy cycle constraints, {time.time()-t0:.1f}s: every {k}-colouring of K_{N} has a monochromatic odd cycle of length <= {L}", flush=True)
            break
        m = set(x for x in s.get_model() if x > 0)
        col = {}
        adj = [[0] * N for _ in range(k)]
        for (u, v) in eid:
            for c in range(k):
                if var(u, v, c) in m:
                    col[(u, v)] = c; adj[c][u] |= 1 << v; adj[c][v] |= 1 << u
        new = []
        for c in range(k):
            for cyc in short_odd_cycles(adj[c], L, a.cap):
                add_cycle(cyc, new)
        if not new:
            print(f"SAT after {it} iterations, {total_added} lazy constraints, {time.time()-t0:.1f}s: a {k}-colouring of K_{N} with NO monochromatic odd cycle of length <= {L} exists", flush=True)
            for u in V:
                print("".join("." if u == v else str(col[(min(u, v), max(u, v))]) for v in V))
            # independent verification: BFS-free check with simple matrix power style test
            break
        for c_ in new: s.add_clause(c_)
        total_added += len(new)
        if it % 20 == 0: print(f"  iter {it}: {total_added} lazy constraints, {time.time()-t0:.0f}s", flush=True)
