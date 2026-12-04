"""Tests of the third description of the cube instances, cube_mitm.py (meet-in-the-middle walk encoding; LEAN_PLAN.md, D.2).
Part 1: the walk clauses alone (`cube_mitm.walk_clauses`) against the oracle `cube_spec.shortest_odd_cycle` (breadth-first search; no SAT): for N = 17, k = 4 and M = 5, 7, 9, 11 (closed walks of length L = M - 2 = 3, 5, 7, 9
        are forbidden) the pair-colour variables of the colours 1..3 are fixed as assumptions to random graphs and the clauses must be satisfiable exactly if all three graphs have odd girth >= M.
        Valid graphs (acceptance) come from subgraphs of pullbacks of C_M and C_(M+2) under random labellings, so they do not come from the CNF; invalid ones from adding one or two random edges to them, from pullbacks of C_(M-2) (odd cycles of exactly the longest forbidden length),
        sparse random graphs and bipartite-plus-edge graphs.
Part 2: the whole instance (`mitm_cnf`: base part of cube_spec.explicit_cnf + walk clauses, without the implied pigeonhole clauses) against the oracle and against build(): `test_cube_full.py --cnf2 mitm` (all its parts: complete solution
        sets of tiny analogues, exact comparison on cells around valid colourings, sampled colourings at the real size with M = 7 and with M = 9, where the meet-in-the-middle CNF is complete).
usage: python test_cube_mitm.py [--quick] [--seed S] [--walk-only]"""
import argparse, itertools, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cube_spec as sp
import cube_mitm as mm
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("--quick", action="store_true"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--walk-only", action="store_true", help="part 1 only (used by mutation_test_mitm.py)")
a = ap.parse_args()
rng = random.Random(a.seed)
failures = 0
N, k = 17, 4
pairs = list(itertools.combinations(range(N), 2))
pid = {e: i for i, e in enumerate(pairs)}
def var(u, v, c):
    if u > v: u, v = v, u
    return 1 + pid[(u, v)] * k + c

print("== part 1: the walk clauses alone against the oracle", flush=True)
for M in (5, 7, 9, 11):
    cl, top = mm.walk_clauses(N, k, M, var, len(pairs) * k)
    S = Solver(name="cadical153", bootstrap_with=cl)
    def pullback(m):
        phi = [rng.randrange(m) for _ in range(N)]; dens = rng.choice([0.4, 0.7, 0.95, 1.0])
        return set(e for e in pairs if (phi[e[0]] - phi[e[1]]) % m in (1, m - 1) and rng.random() < dens)
    def graph(kind):
        if kind == "pullback": return pullback(M)                    # odd girth >= M: accepted
        if kind == "pullback+": return pullback(M) | set(rng.sample(pairs, rng.choice([1, 2])))
        if kind == "short": return pullback(M - 2)                   # odd cycles of length M - 2 (the longest forbidden length) when dense: rejected
        if kind == "long": return pullback(M + 2)                    # odd girth >= M + 2: accepted
        if kind == "sparse":
            p = rng.choice([0.05, 0.1, 0.15, 0.25]); return set(e for e in pairs if rng.random() < p)
        if kind == "bipartite+":
            side = [rng.randrange(2) for _ in range(N)]
            return set(e for e in pairs if side[e[0]] != side[e[1]] and rng.random() < 0.5) | set(rng.sample(pairs, rng.choice([0, 1])))
    ntot = nvalid = bad = 0
    for it in range(150 if a.quick else 600):
        gs = [graph(rng.choice(["pullback"] * 5 + ["long"] * 2 + ["pullback+", "pullback+", "short", "short", "sparse", "bipartite+"])) for _ in range(k - 1)]
        o = all(sp.shortest_odd_cycle(list(g), N) >= M for g in gs)
        lits = [var(u, v, c) if (u, v) in gs[c - 1] else -var(u, v, c) for (u, v) in pairs for c in range(1, k)]
        r = S.solve(assumptions=lits)
        ntot += 1; nvalid += o
        if r != o:
            bad += 1
            if bad <= 3: print(f"  MISMATCH (M = {M}): oracle {o}, clauses {r}, edges {[len(g) for g in gs]}", flush=True)
    S.delete()
    failures += bad
    print(f"  M = {M} (closed walks of length {M - 2}): {len(cl)} clauses, {ntot} colourings ({nvalid} accepted by the oracle), mismatches {bad}", flush=True)

if a.walk_only:
    print("ALL CONSISTENT" if failures == 0 else f"{failures} PROBLEMS")
    sys.exit(0 if failures == 0 else 1)
print("== part 2: the whole instance (test_cube_full.py --cnf2 mitm)", flush=True)
argv = [sys.executable, os.path.join(HERE, "test_cube_full.py"), "--cnf2", "mitm", "--seed", str(a.seed)] + (["--quick"] if a.quick else [])
r = subprocess.run(argv, capture_output=True, text=True, cwd=HERE)
out = r.stdout + r.stderr
print("\n".join("  " + l for l in out.strip().split("\n")), flush=True)
if r.returncode != 0 or "ALL CONSISTENT" not in out: failures += 1
print("ALL CONSISTENT" if failures == 0 else f"{failures} PROBLEMS")
sys.exit(0 if failures == 0 else 1)
