"""Solve the cubes produced by enum_g0.py: for every graph G_0 in the file (colour 0 fixed to G_0, the induced 9-cycle on vertices 0..8 included) ask whether the other
136 - |E(G_0)| pairs can be 3-coloured (colours 1..3) without monochromatic odd cycles of length <= 7 (walk encoding), with colour 0 = G_0 fixed by assumptions in ONE incremental solver
(learned clauses are kept across cubes).  Valid extras: pigeonhole clauses (--implied), lex-leader for the colour swaps (1 2), (2 3), and (--cap) |E(G_c)| <= |E(G_0)| for c = 1..3
(G_0 is a largest class).  usage: python solve_cubes.py graphs.txt [--part i --parts m] [--implied] [--cap] [--solver cadical153] [--out prefix]
Prints SAT lines (and writes the colouring) for any cube that has a solution; a summary at the end.
"""
import argparse, itertools, time, sys
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType
ap = argparse.ArgumentParser()
ap.add_argument("file"); ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1)
ap.add_argument("--implied", action="store_true"); ap.add_argument("--cap", action="store_true")
ap.add_argument("--solver", default="cadical153"); ap.add_argument("--out", default="cube_solution")
ap.add_argument("--limit", type=int, default=10**9); ap.add_argument("--every", type=int, default=500)
a = ap.parse_args()
k, N, L, C = 4, 17, 7, 9
pairs = list(itertools.combinations(range(N), 2))
eid = {p: i for i, p in enumerate(pairs)}
def x(u, v, c):
    if u > v: u, v = v, u
    return 1 + eid[(u, v)] * k + c
nxt = len(pairs) * k + 1
W = {}
def w(c, l, u, v):
    global nxt
    key = (c, l, u, v) if u <= v else (c, l, v, u)
    if key not in W: W[key] = nxt; nxt += 1
    return W[key]
cl = []
for (u, v) in pairs:
    cl.append([x(u, v, c) for c in range(k)])
    for c1 in range(k):
        for c2 in range(c1 + 1, k): cl.append([-x(u, v, c1), -x(u, v, c2)])
for c in range(k):
    for (u, v) in pairs: cl.append([-x(u, v, c), w(c, 1, u, v)])
    for l in range(1, L):
        for u in range(N):
            for v in range(N):
                for t in range(N):
                    if t == v: continue
                    cl.append([-w(c, l, u, v) if u != v else -w(c, l, u, u), -x(v, t, c), w(c, l + 1, u, t)])
    for l in range(3, L + 1, 2):
        for u in range(N): cl.append([-w(c, l, u, u)])
if a.implied:
    KNOWN = {1: 3, 2: 5, 3: 5}
    for j in range(1, k):
        for S in itertools.combinations(range(N), 2 ** j + 1):
            sp = list(itertools.combinations(S, 2))
            for J in itertools.combinations(range(k), j):
                rest = [c for c in range(k) if c not in J]
                cl.append([x(u, v, c) for (u, v) in sp for c in rest])
def lex_leader_colours(pc):
    global nxt
    inv = [0] * k
    for c in range(k): inv[pc[c]] = c
    prev = None
    for (u, v) in pairs:
        for hi in range(k):
            for lo in range(hi):
                cl.append(([-prev] if prev else []) + [-x(u, v, hi), -x(u, v, inv[lo])])
        eq = nxt; nxt += 1
        for c in range(k):
            cl.append(([-prev] if prev else []) + [-x(u, v, c), -x(u, v, inv[c]), eq])
        prev = eq
for c in (1, 2):
    pc = list(range(k)); pc[c], pc[c + 1] = c + 1, c
    lex_leader_colours(pc)
caps = {}
if a.cap:
    # totalizer per colour c = 1..3 over its 136 edge variables; "count <= m" is assumed per cube through the output bit "count >= m+1" being false
    from pysat.card import ITotalizer
    tots = {}
    for c in range(1, k):
        t = ITotalizer(lits=[x(u, v, c) for (u, v) in pairs], ubound=60, top_id=nxt)
        nxt = max(nxt, t.top_id + 1); cl.extend(t.cnf.clauses); tots[c] = t
s = Solver(name=a.solver, bootstrap_with=cl)
free = [(u, v) for (u, v) in pairs if not (u < C and v < C)]
assert len(free) == 100
lines = [l.strip() for l in open(a.file) if l.strip()]
mine = [(i, l) for i, l in enumerate(lines) if i % a.parts == a.part][: a.limit]
t0 = time.time(); nsat = 0; slow = 0; worst = 0.0
for n_done, (i, l) in enumerate(mine):
    adj = set()
    for u in range(C):
        adj.add((u, (u + 1) % C) if u < (u + 1) % C else ((u + 1) % C, u))
    for (u, v), b in zip(free, l):
        if b == "1": adj.add((u, v))
    assum = [x(u, v, 0) if (u, v) in adj else -x(u, v, 0) for (u, v) in pairs]
    if a.cap:
        m = len(adj)
        for c in range(1, k): assum.append(-tots[c].rhs[m])        # count_c <= m
    t1 = time.time()
    r = s.solve(assumptions=assum)
    dt = time.time() - t1; worst = max(worst, dt)
    if dt > 5: slow += 1
    if r:
        nsat += 1
        mod = set(v for v in s.get_model() if v > 0)
        col = [[-1] * N for _ in range(N)]
        for (u, v) in pairs:
            for c in range(k):
                if x(u, v, c) in mod: col[u][v] = col[v][u] = c
        fn = f"{a.out}_{i}.txt"
        with open(fn, "w") as f:
            for r_ in range(N): f.write("".join("." if r_ == j else str(col[r_][j]) for j in range(N)) + "\n")
        print(f"SAT cube {i} ({len(adj)} edges in G_0): colouring written to {fn}", flush=True)
    if (n_done + 1) % a.every == 0 or n_done + 1 == len(mine):
        print(f"  {n_done+1}/{len(mine)} cubes, {nsat} SAT, {slow} slower than 5 s, worst {worst:.1f} s, {time.time()-t0:.0f} s", flush=True)
print(f"DONE part {a.part}/{a.parts}: {len(mine)} cubes, {nsat} SAT, {time.time()-t0:.0f} s", flush=True)
