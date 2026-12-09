"""Second, independent solution of the cube instances (LEAN_PLAN.md, D.2): the CNF of cube_spec.explicit_cnf (no walk variables; one-colour-per-pair, cycle pairs, pullback restriction,
totalizer cardinalities, all triangles and 5-cycles written out) is solved with lazy clause generation for the longer odd cycles: whenever the solver returns a colouring, ALL odd cycles of length <= M - 2 in the
colour classes 1..k-1 are listed by depth-first search and the clause "not all edges of this cycle in colour c" is added for every colour c in 1..k-1; this repeats until the solver answers UNSAT (the cube is infeasible) or a colouring
without such a cycle is found (checked again by cube_spec.violations, then written out: a SAT answer would be a colouring with odd girth >= M in every class when combined with the pullback structure).
Every added clause excludes a monochromatic odd cycle, so it is valid for the real problem; UNSAT of the relaxation therefore proves the cube infeasible, by an encoding that shares no code with build().
usage: python cube_indep_solve.py IDX [--M 9] [--k 4] [--N 17] [--timeout SEC] [--solver cadical153]"""
import argparse, itertools, os, sys, time, threading
import cube_spec as sp
import oddcycle_c9_cubes as cc
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("idx", type=int); ap.add_argument("--M", type=int, default=9); ap.add_argument("--k", type=int, default=4); ap.add_argument("--N", type=int, default=17)
ap.add_argument("--timeout", type=float, default=0); ap.add_argument("--solver", default="cadical153"); ap.add_argument("--no-pigeon", action="store_true", help="omit the implied pigeonhole clauses (requirement (6); slower)")
a = ap.parse_args()
k, N, M = a.k, a.N, a.M
L = M - 2
cc.configure(k, N, M)
prof = cc.profiles()[a.idx]
t0 = time.time()
cl, var, top = sp.explicit_cnf(prof, k, N, M, pigeon=not a.no_pigeon)
print(f"cube {a.idx} profile {prof}: independent CNF with {len(cl)} clauses{'' if not a.no_pigeon else ' (no pigeonhole clauses)'} ({time.time() - t0:.1f} s)", flush=True)
s = Solver(name=a.solver, bootstrap_with=cl)
pairs = list(itertools.combinations(range(N), 2))

def all_odd_cycles(edges, maxlen):
    """every cycle of odd length <= maxlen of the graph, once, as a vertex tuple"""
    adj = [[] for _ in range(N)]
    for (u, v) in edges: adj[u].append(v); adj[v].append(u)
    out = []
    def dfs(start, path, onpath):
        u = path[-1]
        for v in adj[u]:
            if v == start and len(path) >= 3 and len(path) % 2 == 1 and path[1] < path[-1]:
                out.append(tuple(path))
            elif v > start and v not in onpath and len(path) < maxlen:
                onpath.add(v); path.append(v); dfs(start, path, onpath); path.pop(); onpath.discard(v)
    for st in range(N): dfs(st, [st], {st})
    return out

it = 0; added = 0
timer = None
if a.timeout:                  # CaDiCaL in python-sat cannot be interrupted: a watchdog thread ends the whole process
    def _fire():
        print(f"cube {a.idx}: TIMEOUT after {it} rounds, {added} cycle clauses ({time.time() - t0:.0f} s)", flush=True); os._exit(3)
    timer = threading.Timer(a.timeout, _fire); timer.daemon = True; timer.start()
while True:
    res = s.solve()
    if res is False:
        print(f"cube {a.idx}: UNSAT by the independent encoding after {it} rounds, {added} lazily added cycle clauses ({time.time() - t0:.0f} s)", flush=True)
        break
    it += 1
    model = set(l for l in s.get_model() if l > 0)
    n_new = 0
    for c in range(1, k):
        edges = [(u, v) for (u, v) in pairs if var(u, v, c) in model]
        for cyc in all_odd_cycles(edges, L):
            if len(cyc) <= 5: continue                       # triangles and 5-cycles are already written out
            for c2 in range(1, k):
                s.add_clause([-var(cyc[t], cyc[(t + 1) % len(cyc)], c2) for t in range(len(cyc))]); n_new += 1
    added += n_new
    if it <= 5 or it % 10 == 0 or n_new == 0:
        print(f"  round {it}: {n_new} new cycle clauses (total {added}) ({time.time() - t0:.0f} s)", flush=True)
    if n_new == 0:
        asg = {(u, v): [c for c in range(k) if var(u, v, c) in model] for (u, v) in pairs}
        viol = sp.violations(asg, prof, k, N, M)
        print(f"cube {a.idx}: SAT; independent re-check of the specification: {'passes' if not viol else sorted(viol)} ({time.time() - t0:.0f} s)", flush=True)
        with open(f"cube_indep_{a.idx}_M{M}.txt", "w") as f:
            for u in range(N): f.write("".join("." if u == v else str(asg[(min(u, v), max(u, v))][0]) for v in range(N)) + "\n")
        break
if timer: timer.cancel()
