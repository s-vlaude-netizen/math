"""Test of the cardinality clauses of the REAL cube instance (oddcycle_c9_cubes.build): at least 34 pairs of colour 0 and at most 41 pairs of each of the colours 1..3.
The cardinality clauses (those with auxiliary counter variables, i.e. a variable id above every walk variable) are sliced out of build(); for colourings with prescribed colour counts around the thresholds
(n0 in 32..36, one of n1..n3 in 39..43, the rest split evenly) they must be satisfiable, with the colouring as assumptions, exactly if n0 >= 34 and all of n1, n2, n3 <= 41.   usage: python test_cube_cardinality.py [samples]"""
import sys, random
import oddcycle_c9_cubes as cc
from pysat.solvers import Solver

samples = int(sys.argv[1]) if len(sys.argv) > 1 else 300
k, N, L = cc.k, cc.N, cc.L
P = cc.profiles()
cl, x, eid, lab = cc.build(P[20], implied=False, sym=False)
n_one = len(eid) * (1 + k * (k - 1) // 2)
per_colour = len(eid) + (L - 1) * N * N * (N - 1) + len(range(3, L + 1, 2)) * N
cut = n_one + (k - 1) * per_colour
maxwalk = max(abs(l) for c in cl[:cut] for l in c)
card = [c for c in cl[cut:] if max(abs(l) for l in c) > maxwalk]
rest = [c for c in cl[cut:] if max(abs(l) for l in c) <= maxwalk]
assert all(len(c) == 1 for c in rest), "the other clauses after the walk part should be unit clauses (pullback restriction)"
print(f"{len(card)} cardinality clauses, {len(rest)} unit clauses of the pullback restriction", flush=True)
rng = random.Random(7)
cells = list(eid)
solver = Solver(name="cadical153", bootstrap_with=cl[:n_one] + card)
bad = 0; acc = 0
for it in range(samples):
    n = [0] * k
    n[0] = rng.randint(32, 36)
    if it % 4 == 0: n[0] = rng.randint(34, 40)
    c = rng.randint(1, k - 1)
    n[c] = rng.randint(39, 43)
    others = [t for t in range(1, k) if t != c]
    left = len(cells) - n[0] - n[c]
    n[others[0]] = left // 2; n[others[1]] = left - left // 2
    order = list(range(len(cells))); rng.shuffle(order)
    col = {}; pos = 0
    for colr in range(k):
        for _ in range(n[colr]): col[cells[order[pos]]] = colr; pos += 1
    oracle = n[0] >= 34 and all(n[t] <= 41 for t in range(1, k))
    res = solver.solve(assumptions=[x(u, v, cc_) for (u, v), cc_ in col.items()])
    acc += oracle
    if res != oracle: bad += 1; print("MISMATCH counts", n, "oracle", oracle, "clauses", res)
print(f"{samples} colourings with counts near the thresholds: {acc} within the bounds, {samples - acc} outside; mismatches: {bad}")
print("ALL CONSISTENT" if bad == 0 else "MISMATCHES")
