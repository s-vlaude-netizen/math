"""Cube generation for the Erdős 609 instance k = 4, N = 17, L = 7 (is there a 4-colouring of K_17 with odd girth >= 9 in every colour?).

Facts used (README.md, "k = 4: L(4) is 7 or 9"): in such a colouring the largest colour class G_0 has >= 34 = 136/4 edges, is non-bipartite (pigeonhole lemma), hence has shortest odd cycle
exactly 9 (non-bipartite graphs with odd girth >= 11 on 17 vertices have <= 32 edges, SAT: `edgebound.py 17 11 33` is UNSAT), so it contains an induced 9-cycle; and it has no independent set
of 9 vertices (the 9 vertices would carry a 3-colouring of K_9, which has a monochromatic odd cycle of length <= 5 because L(3) = 5).
So every solution has, after relabelling, colour 0 = a graph G_0 with: induced 9-cycle 0-1-...-8-0, odd girth >= 9, alpha <= 8, >= 34 edges, (and every other class <= |E(G_0)| edges).
This script enumerates all such G_0 up to the symmetry group H = (dihedral group of the cycle) x S_8 (outside vertices 9..16) with the lex-leader constraints, then removes duplicates
by a canonical form (pynauty, cycle vertices and outside vertices as two cells).  Output: g0_graphs.txt, one graph per line (the 100 free pair indicators as a 0/1 string, order: (i,o) for i in 0..8, o in 9..16, then (o,o') o<o').
usage: python enum_g0.py [--min-edges 34] [--limit N]
"""
import argparse, itertools, time
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType
import pynauty
ap = argparse.ArgumentParser()
ap.add_argument("--min-edges", type=int, default=34); ap.add_argument("--limit", type=int, default=10**9)
ap.add_argument("--out", default="g0_graphs.txt"); ap.add_argument("--solver", default="cadical153")
a = ap.parse_args()
N, C, L = 17, 9, 7
pairs = list(itertools.combinations(range(N), 2))
eid = {p: i + 1 for i, p in enumerate(pairs)}
def e(u, v): return eid[(u, v)] if u < v else eid[(v, u)]
nxt = len(pairs) + 1
cl = []
def cyc_adj(i, j): return (j - i) % C in (1, C - 1)
free = []
for (u, v) in pairs:
    if u < C and v < C:
        cl.append([e(u, v)] if cyc_adj(u, v) else [-e(u, v)])
    else:
        free.append((u, v))
assert len(free) == 100
# odd girth >= 9: no odd closed walk of length <= 7
W = {}
def w(l, u, v):
    global nxt
    key = (l, u, v) if u <= v else (l, v, u)
    if key not in W: W[key] = nxt; nxt += 1
    return W[key]
for (u, v) in pairs: cl.append([-e(u, v), w(1, u, v)])
for l in range(1, L):
    for u in range(N):
        for v in range(N):
            for t in range(N):
                if t == v: continue
                cl.append([-w(l, u, v), -e(v, t), w(l + 1, u, t)])
for l in range(3, L + 1, 2):
    for u in range(N): cl.append([-w(l, u, u)])
# alpha <= 8
for S in itertools.combinations(range(N), 9):
    sp = [e(u, v) for (u, v) in itertools.combinations(S, 2)]
    if any(cyc_adj(u, v) for (u, v) in itertools.combinations(S, 2) if u < C and v < C): continue
    cl.append([p for p in sp if not (False)])
# at least min-edges edges
card = CardEnc.atleast(lits=[e(u, v) for (u, v) in pairs], bound=a.min_edges, top_id=nxt, encoding=EncType.totalizer)
cl.extend(card.clauses); nxt = max(nxt, card.nv + 1)
# lex-leader (booleans): adjacency row-major cells, x <= image under sigma, "true > false"
def lex_leader(sigma):
    global nxt
    prev = None
    for (u, v) in pairs:
        su, sv = sigma[u], sigma[v]
        if (min(su, sv), max(su, sv)) == (u, v): continue
        # left true, right false is forbidden while equal so far   (value true = 1 > false = 0)
        cl.append(([-prev] if prev else []) + [-e(u, v), e(su, sv)])
        eq = nxt; nxt += 1
        cl.append(([-prev] if prev else []) + [e(u, v), e(su, sv), eq])
        cl.append(([-prev] if prev else []) + [-e(u, v), -e(su, sv), eq])
        prev = eq
ident = list(range(N))
for i, j in itertools.combinations(range(C, N), 2):
    s = ident[:]; s[i], s[j] = j, i; lex_leader(s)
rot = ident[:]
for i in range(C): rot[i] = (i + 1) % C
lex_leader(rot)
refl = ident[:]
for i in range(C): refl[i] = (-i) % C
lex_leader(refl)
print(f"{nxt-1} variables, {len(cl)} clauses", flush=True)
s = Solver(name=a.solver, bootstrap_with=cl)
t0 = time.time(); seen = {}; total = 0
def canon(bits):
    adj = {i: [] for i in range(N)}
    for (u, v) in pairs:
        if (u < C and v < C and cyc_adj(u, v)): adj[u].append(v)
    for (u, v), b in zip(free, bits):
        if b: adj[u].append(v)
    g = pynauty.Graph(N, directed=False, adjacency_dict=adj, vertex_coloring=[set(range(C)), set(range(C, N))])
    return pynauty.certificate(g)
while total < a.limit and s.solve():
    m = s.get_model()
    bits = tuple(1 if m[e(u, v) - 1] > 0 else 0 for (u, v) in free)
    total += 1
    key = canon(bits)
    if key not in seen: seen[key] = bits
    s.add_clause([-e(u, v) if b else e(u, v) for (u, v), b in zip(free, bits)])
    if total % 2000 == 0: print(f"  {total} labelled solutions, {len(seen)} classes, {time.time()-t0:.0f} s", flush=True)
print(f"done: {total} labelled solutions, {len(seen)} classes up to isomorphism ({time.time()-t0:.0f} s); exhausted: {total < a.limit}", flush=True)
with open(a.out, "w") as f:
    for bits in seen.values(): f.write("".join(map(str, bits)) + "\n")
