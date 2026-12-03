"""Test of the walk-encoding part of the REAL cube instance (oddcycle_c9_cubes.build) against an independent oracle.
The clauses "exactly one colour per pair" + "no odd closed walk of length <= 7 in colours 1..3" are sliced out of build(); for random colourings of the 136 pairs (colour 0 unrestricted here) the clauses,
with the colouring as assumptions, must be satisfiable exactly if every class of colours 1..3 has odd girth >= 9, computed by BFS in the bipartite double cover (independent code).
usage: python test_cube_walk.py [samples]"""
import sys, itertools, random
from collections import deque
import oddcycle_c9_cubes as cc
from pysat.solvers import Solver

samples = int(sys.argv[1]) if len(sys.argv) > 1 else 400
k, N, L = cc.k, cc.N, cc.L
P = cc.profiles()
cl, x, eid, lab = cc.build(P[20], implied=False, sym=False)
n_one = len(eid) * (1 + k * (k - 1) // 2)
per_colour = len(eid) + (L - 1) * N * N * (N - 1) + len(range(3, L + 1, 2)) * N
cut = n_one + (k - 1) * per_colour
walk = cl[:cut]
u0, v0 = next(iter(eid))
assert cl[n_one] == [-x(u0, v0, 1), cl[n_one][1]] and len(cl[n_one]) == 2, "slice start"
assert len(cl[cut - 1]) == 1 and cl[cut - 1][0] < 0, "slice end (negated closed-walk variable)"
assert len(cl[cut]) == 1 and cl[cut][0] < 0, "next clause is a unit clause of the pullback restriction (colour 0 forbidden on a non-pullback pair)"
def odd_girth(edges):
    adj = [[] for _ in range(N)]
    for (u, v) in edges: adj[u].append(v); adj[v].append(u)
    best = 10 ** 9
    for r in range(N):
        dist = {(r, 0): 0}; q = deque([(r, 0)])
        while q:
            (u, p) = q.popleft()
            for v in adj[u]:
                s = (v, 1 - p)
                if s not in dist: dist[s] = dist[(u, p)] + 1; q.append(s)
        if (r, 1) in dist: best = min(best, dist[(r, 1)])
    return best
rng = random.Random(2024)
solver = Solver(name="cadical153", bootstrap_with=walk)
bad = 0; yes = 0; no = 0
shortest = {}
for it in range(samples):
    col = {}
    if it % 2 == 0:                                   # sparse random classes (mostly short odd cycles or bipartite)
        qs = [0.0] + [rng.choice([0.03, 0.05, 0.08, 0.12, 0.18]) for _ in range(k - 1)]
        for (u, v) in eid:
            c = 0
            for cc_ in range(1, k):
                if rng.random() < qs[cc_]: c = cc_; break
            col[(u, v)] = c
    else:                                             # boundary cases: each class is a random subset of a pullback of C_9 (odd girth >= 9) plus possibly one extra edge
        for e in eid: col[e] = 0
        for cc_ in range(1, k):
            phi = [rng.randrange(9) for _ in range(N)]
            dens = rng.choice([0.5, 0.7, 0.9])
            for (u, v) in eid:
                if col[(u, v)] == 0 and (phi[u] - phi[v]) % 9 in (1, 8) and rng.random() < dens: col[(u, v)] = cc_
            if rng.random() < 0.7:
                e = rng.choice([e for e in eid if col[e] == 0] or [next(iter(eid))])
                col[e] = cc_
    ok = all(odd_girth([e for e, c in col.items() if c == cc_]) > L for cc_ in range(1, k))
    g = [odd_girth([e for e, c in col.items() if c == cc_]) for cc_ in range(1, k)]
    for t in g: shortest[min(t, 99)] = shortest.get(min(t, 99), 0) + 1
    res = solver.solve(assumptions=[x(u, v, c) for (u, v), c in col.items()])
    yes += ok; no += (not ok)
    if res != ok: bad += 1; print("MISMATCH", it, "oracle", ok, "clauses", res, "odd girths", g)
print(f"{samples} random colourings: {yes} without odd cycles of length <= {L} in colours 1..{k-1}, {no} with one; mismatches: {bad}")
print("odd girth of the sampled classes (99 = bipartite or no cycle, 17+ rare):", dict(sorted(shortest.items())))
print("ALL CONSISTENT" if bad == 0 else "MISMATCHES")
