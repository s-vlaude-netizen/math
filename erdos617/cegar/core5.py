"""Why does the non-group Latin square of order 5 admit no balanced completion?  Extract a small unsatisfiable core of balance clauses.
Each balance clause (set S, free colour c) gets a selector; the base constraints (one colour per pair) are hard.  Deletion-based minimisation."""
import itertools, sys, time, random
import numpy as np
from pysat.solvers import Solver
L = [[int(ch) for ch in l.strip()] for l in open(sys.argv[1]) if l.strip()]
r = len(L); N = r * r; F = r - 3
cellrow = np.arange(N) // r; cellcol = np.arange(N) % r
sym = np.array([L[i // r][i % r] for i in range(N)])
tight = (cellrow[:, None] == cellrow[None, :]) | (cellcol[:, None] == cellcol[None, :]) | (sym[:, None] == sym[None, :])
np.fill_diagonal(tight, False)
H = [(u, v) for u in range(N) for v in range(u + 1, N) if not tight[u, v]]
hid = {p: k for k, p in enumerate(H)}
var = lambda k, c: 1 + k * F + (c - 3)
nv = len(H) * F
groups = {}
for S in itertools.combinations(range(N), r + 1):
    fr = tuple(sorted(hid[p] for p in itertools.combinations(S, 2) if p in hid))
    groups.setdefault(fr, S)
items = list(groups.items())
print(len(items), "distinct free-pair sets")
s = Solver(name="cadical153")
for k in range(len(H)):
    s.add_clause([var(k, c) for c in range(3, r)])
    for c1 in range(3, r):
        for c2 in range(c1 + 1, r): s.add_clause([-var(k, c1), -var(k, c2)])
sel = {}
nxt = nv + 1
for idx, (fr, S) in enumerate(items):
    for c in range(3, r):
        sel[(idx, c)] = nxt
        s.add_clause([-nxt] + [var(k, c) for k in fr]); nxt += 1
assum = list(sel.values())
print("solve:", s.solve(assumptions=assum))
core = s.get_core()
print("initial core size", len(core))
inv = {v: key for key, v in sel.items()}
# deletion-based minimisation
core = list(core); random.seed(1)
i = 0
while i < len(core):
    trial = core[:i] + core[i + 1:]
    if not s.solve(assumptions=trial):
        core = [x for x in s.get_core()] if s.get_core() else trial
        i = 0 if len(core) < len(trial) else i
        core = [x for x in core]
        # keep order stable
    else:
        i += 1
print("minimal core size", len(core))
rows = {}
for v in core:
    idx, c = inv[v]
    fr, S = items[idx]
    cells = [(x // r, x % r, L[x // r][x % r]) for x in S]
    print("colour", c, "set (row,col,symbol):", cells, "free pairs:", len(fr))
