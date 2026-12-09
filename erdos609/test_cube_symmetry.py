"""Test of the lex-leader (symmetry-breaking) clauses of the REAL cube instances of oddcycle_c9_cubes.py (the earlier test_lex_leader.py tests a copy of the code pattern on a toy instance).
For a cube profile, the clauses added by build(profile, sym=True) beyond build(profile, sym=False) (they come last) are checked against the definition:
the clauses must hold for a colouring M of the 136 pairs exactly if, for every generator g in {transposition of two outside vertices with equal labels} + {colour swaps (1 2), (2 3)},
M <=lex g(M), where cells are compared in the order of the pairs (u < v) and g(M)(u, v) = pi(M(sigma u, sigma v)).
Tested on random colourings (rejection side) and on colourings that are local minima for all generators, reached by descent from random colourings (acceptance side), so both directions get exercised;
the oracle below is independent of the clause construction.  usage: python test_cube_symmetry.py [profile indices ...] [--samples N]"""
import sys, itertools, random
import oddcycle_c9_cubes as cc
from pysat.solvers import Solver

samples = int(sys.argv[sys.argv.index("--samples") + 1]) if "--samples" in sys.argv else 300
argv = sys.argv[1:]
if "--samples" in argv: del argv[argv.index("--samples"):argv.index("--samples") + 2]
args = [t for t in argv if not t.startswith("--")]
idxs = [int(t) for t in args if t.isdigit()] or [20, 6, 0]
P = cc.profiles()
k, N, C = cc.k, cc.N, cc.C
rng = random.Random(12345)
tot_bad = 0
for idx in idxs:
    profile = P[idx]
    cl_no, x, eid, lab = cc.build(profile, sym=False)
    cl_all, x2, eid2, lab2 = cc.build(profile, sym=True)
    assert cl_all[:len(cl_no)] == cl_no
    sym_cl = cl_all[len(cl_no):]
    cells = list(eid)
    gens = []
    for i, j in itertools.combinations(range(C, N), 2):
        if lab[i] == lab[j]:
            s = list(range(N)); s[i], s[j] = j, i; gens.append((s, list(range(k))))
    for c in range(1, k - 1):
        pc = list(range(k)); pc[c], pc[c + 1] = c + 1, c
        gens.append((list(range(N)), pc))
    cellindex = {cell: t for t, cell in enumerate(cells)}
    def act(M, sigma, pi):                       # (g M)(u, v) = pi(M(sigma u, sigma v))
        out = []
        for (u, v) in cells:
            su, sv = sigma[u], sigma[v]
            out.append(pi[M[cellindex[(min(su, sv), max(su, sv))]]])
        return out
    def oracle(M):                                # M <=lex g(M) for all generators
        return all(M <= act(M, s, p) for (s, p) in gens)
    solver = Solver(name="cadical153", bootstrap_with=sym_cl)
    def clauses_accept(M):
        assum = [x(u, v, M[t]) for t, (u, v) in enumerate(cells)]
        return solver.solve(assumptions=assum)
    bad = 0; acc = 0; rej = 0
    for it in range(samples):
        M = [rng.randrange(k) for _ in cells]
        if it % 2 == 1:                           # descent to a local minimum for all generators
            for _ in range(10 ** 4):
                moved = False
                for (s, p) in gens:
                    G = act(M, s, p)
                    if G < M: M = G; moved = True
                if not moved: break
        o = oracle(M); c_ = clauses_accept(M)
        acc += o; rej += (not o)
        if o != c_:
            bad += 1; print(f"  MISMATCH profile {idx}: oracle {o}, clauses {c_}")
    solver.delete()
    tot_bad += bad
    print(f"profile {idx} {profile}: {len(gens)} generators, {len(sym_cl)} symmetry clauses; {samples} colourings: {acc} satisfy all generator constraints, {rej} violate one; mismatches between clauses and oracle: {bad}", flush=True)
print("ALL CONSISTENT" if tot_bad == 0 else f"{tot_bad} MISMATCHES")
