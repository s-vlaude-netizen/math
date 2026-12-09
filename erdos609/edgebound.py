"""Maximum number of edges of a NON-BIPARTITE graph on n vertices with odd girth >= g (no odd cycle of length < g), by SAT.

usage: python edgebound.py n g M      decides whether such a graph with >= M edges exists
       python edgebound.py n g        finds the maximum by increasing M

Every non-bipartite graph contains an induced shortest odd cycle C (length l >= g, l odd, l <= n); after relabelling it is
0,1,..,l-1 in cyclic order, so for every l the cycle edges are fixed true, the other pairs inside C false, and the solver decides
whether the remaining pairs can be chosen so that no odd closed walk of length <= g-2 exists (equivalent to no odd cycle of
length <= g-2) and the total number of edges is >= M.  The union over l of the answers is the answer for the class.
Walk encoding: w[l][u][v] is implied by walks of length l from u to v; closed odd walks of length l <= g-2 are forbidden.
"""
import sys, itertools
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

def build_cnf(n, g, M, ell):
    """CNF of 'there is a graph on n vertices with an induced odd cycle 0..ell-1, no odd closed walk of length <= g - 2, and >= M edges'; returns (clauses, pid) with pid[(u, v)] the edge variable of u < v"""
    pid = {}
    cnt = 0
    for u in range(n):
        for v in range(u + 1, n):
            cnt += 1; pid[(u, v)] = cnt
    def e(u, v): return pid[(u, v)] if u < v else pid[(v, u)]
    top = cnt
    clauses = []
    maxl = g - 2
    w = {}
    for l in range(1, maxl + 1):
        for u in range(n):
            for v in range(n):
                if l == 1:
                    if u != v: w[(1, u, v)] = e(u, v)
                else:
                    top += 1; w[(l, u, v)] = top
    for l in range(1, maxl):
        for u in range(n):
            for v in range(n):
                if (l, u, v) not in w: continue
                for t in range(n):
                    if t == v: continue
                    # walk u -> v (length l), edge v - t  =>  walk u -> t (length l + 1)
                    clauses.append([-w[(l, u, v)], -e(v, t), w[(l + 1, u, t)]])
    for l in range(3, maxl + 1, 2):
        for u in range(n):
            clauses.append([-w[(l, u, u)]])
    # the induced odd cycle 0..ell-1
    for i in range(ell):
        for j in range(i + 1, ell):
            adjacent = (j == i + 1) or (i == 0 and j == ell - 1)
            clauses.append([e(i, j)] if adjacent else [-e(i, j)])
    lits = list(pid.values())
    card = CardEnc.atleast(lits=lits, bound=M, top_id=top, encoding=EncType.seqcounter)
    clauses.extend(card.clauses)
    return clauses, pid

def feasible(n, g, M, ell, solver="cadical153", want_model=False):
    clauses, pid = build_cnf(n, g, M, ell)
    s = Solver(name=solver, bootstrap_with=clauses)
    r = s.solve()
    model = s.get_model() if (r and want_model) else None
    s.delete()
    if want_model and r:
        edges = [(u, v) for (u, v), x in pid.items() if model[x - 1] > 0]
        return True, edges
    return r, None

def exists(n, g, M, verbose=True):
    for ell in range(g, n + 1, 2):
        r, edges = feasible(n, g, M, ell, want_model=True)
        if verbose: print(f"  n={n} g={g} M={M} shortest odd cycle {ell}: {'SAT' if r else 'UNSAT'}", flush=True)
        if r: return True, edges
    return False, None

if __name__ == "__main__":  # noqa
    n, g = int(sys.argv[1]), int(sys.argv[2])
    if len(sys.argv) > 3:
        ok, edges = exists(n, g, int(sys.argv[3]))
        print("EXISTS" if ok else "NONE", flush=True)
    else:
        M = 1; best = None
        while True:
            ok, edges = exists(n, g, M, verbose=False)
            if not ok: break
            best = (M, edges); M = len(edges) + 1
        print(f"n={n} g={g}: maximum number of edges of a non-bipartite graph = {len(best[1]) if best else None}")
