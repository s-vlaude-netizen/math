"""Lemma check (CEGAR): every graph G on 17 vertices with
  (a) vertices 0..8 an induced 9-cycle 0-1-...-8-0,
  (b) no odd cycle of length <= 7 (odd girth >= 9),
  (c) at least MIN edges (34 for the largest colour class of a 4-colouring of K_17 with odd girth >= 9),
  (d) independence number <= 8 (optional, --alpha; true for every colour class of such a colouring, README item 1),
has a homomorphism to C_9 (which WLOG is the identity on the cycle 0..8, since every homomorphism C_9 -> C_9 is an automorphism).
UNSAT  => the lemma holds (then the colour class of largest size is a subgraph of the pullback of C_9 under some labelling; this justifies splitting by the fibre profile).
SAT    => a counterexample graph (printed, edge list) without homomorphism to C_9.
Method: unknown G (one Boolean per pair; induced cycle, walk encoding of odd girth, cardinality, lex-leader symmetry breaking for the 8 outside vertices and the dihedral group of the cycle);
each time a graph is found it is mapped to C_9 by SAT and then the labelling is improved greedily; the clause "some edge of G joins two vertices whose labels are not adjacent" is added.
Every blocking clause is valid for any counterexample (a graph without homomorphism to C_9 cannot lie inside the pullback of any labelling that is the identity on the cycle), whatever the
labelling-finder returns, so the final CNF (--dump) can be re-solved by any other solver: UNSAT there is the whole proof of the lemma.
usage: python lemma_hom_cegar.py [--min 34] [--alpha] [--maxit 100000] [--solver cadical153] [--dump FILE]"""
import argparse, itertools, time, random
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

ap = argparse.ArgumentParser()
ap.add_argument("--min", type=int, default=34); ap.add_argument("--alpha", action="store_true"); ap.add_argument("--maxit", type=int, default=100000)
ap.add_argument("--solver", default="cadical153"); ap.add_argument("--n", type=int, default=17); ap.add_argument("--C", type=int, default=9)
ap.add_argument("--dump", default=None, help="on UNSAT write the final CNF (constraints + all blocking clauses) in DIMACS format to this file, to re-solve it with other solvers")
ap.add_argument("--selftest", action="store_true", help="n = 16: check that K_{16/7} satisfies the constraints and has no homomorphism to C_9 (tests the two components)")
a = ap.parse_args()
N, C = a.n, a.C
L = C - 2                                         # odd cycles of length <= C-2 are forbidden
t0 = time.time()
eid = {}
for u, v in itertools.combinations(range(N), 2): eid[(u, v)] = len(eid) + 1
def e(u, v): return eid[(u, v)] if u < v else eid[(v, u)]
nxt = len(eid) + 1
W = {}
def w(l, u, v):
    global nxt
    key = (l, u, v) if u <= v else (l, v, u)
    if key not in W: W[key] = nxt; nxt += 1
    return W[key]
cl = []
for (u, v) in eid: cl.append([-e(u, v), w(1, u, v)])
for l in range(1, L):
    for u in range(N):
        for v in range(N):
            for t in range(N):
                if t == v: continue
                cl.append([-w(l, u, v), -e(v, t), w(l + 1, u, t)])
for l in range(3, L + 1, 2):
    for u in range(N): cl.append([-w(l, u, u)])
for i in range(C):
    for j in range(i + 1, C):
        cl.append([e(i, j)] if (j == i + 1 or (i == 0 and j == C - 1)) else [-e(i, j)])
if a.alpha:
    for S in itertools.combinations(range(N), 9):
        cl.append([e(u, v) for (u, v) in itertools.combinations(S, 2)])
enc = CardEnc.atleast(lits=list(eid.values()), bound=a.min, top_id=nxt, encoding=EncType.seqcounter)
cl.extend(enc.clauses); nxt = max(nxt, enc.nv + 1)
cells = list(eid)
def lex_leader(sigma):
    global nxt
    prev = None
    for (u, v) in cells:
        su, sv = sigma[u], sigma[v]
        if (min(su, sv), max(su, sv)) == (u, v): continue
        cl.append(([-prev] if prev else []) + [-e(u, v), e(su, sv)])
        q = nxt; nxt += 1
        cl.append(([-prev] if prev else []) + [-e(u, v), -e(su, sv), q])
        cl.append(([-prev] if prev else []) + [e(u, v), e(su, sv), q])
        prev = q
ident = list(range(N))
if not a.selftest:
    for i, j in itertools.combinations(range(C, N), 2):
        s = ident[:]; s[i], s[j] = j, i; lex_leader(s)
    rot = ident[:]
    for i in range(C): rot[i] = (i + 1) % C
    lex_leader(rot)
    refl = ident[:]
    for i in range(C): refl[i] = (-i) % C
    lex_leader(refl)
print(f"G-solver: {nxt-1} variables, {len(cl)} clauses ({time.time()-t0:.1f} s)", flush=True)
S = Solver(name=a.solver, bootstrap_with=cl)
adjlab = lambda x, y: (x - y) % C in (1, C - 1)

def find_hom(edges):
    """homomorphism to C_C that is the identity on 0..C-1; None if there is none"""
    H = Solver(name="cadical153")
    var = lambda v, r: 1 + v * C + r
    for v in range(N):
        H.add_clause([var(v, r) for r in range(C)])
        for r1, r2 in itertools.combinations(range(C), 2): H.add_clause([-var(v, r1), -var(v, r2)])
    for i in range(C): H.add_clause([var(i, i)])
    for (u, v) in edges:
        for r in range(C):
            H.add_clause([-var(u, r), var(v, (r + 1) % C), var(v, (r - 1) % C)])
            H.add_clause([-var(v, r), var(u, (r + 1) % C), var(u, (r - 1) % C)])
    if not H.solve(): return None
    m = set(x for x in H.get_model() if x > 0)
    phi = [next(r for r in range(C) if var(v, r) in m) for v in range(N)]
    assert phi[:C] == list(range(C))        # a blocking clause is valid only because phi is the identity on the cycle
    # greedy improvement of the pullback size: relabel single vertices while staying a homomorphism
    nb = {v: set() for v in range(N)}
    for (u, v) in edges: nb[u].add(v); nb[v].add(u)
    improved = True
    while improved:
        improved = False
        for v in range(C, N):
            ok = [r for r in range(C) if all(adjlab(r, phi[x]) for x in nb[v])]
            best = max(ok, key=lambda r: sum(1 for x in range(N) if x != v and adjlab(r, phi[x])))
            cur = sum(1 for x in range(N) if x != v and adjlab(phi[v], phi[x]))
            if sum(1 for x in range(N) if x != v and adjlab(best, phi[x])) > cur:
                phi[v] = best; improved = True
    return phi

if a.selftest:
    from collections import deque
    n16 = 16; conn = {7, 8, 9}
    adj = {v: [(v + d) % n16 for d in conn] for v in range(n16)}
    # shortest odd cycle through vertex 0 by BFS in the bipartite double cover, with parents
    dist = {(0, 0): 0}; par = {}; dq = deque([(0, 0)])
    while dq:
        v, p = dq.popleft()
        for x in adj[v]:
            st = (x, 1 - p)
            if st not in dist: dist[st] = dist[(v, p)] + 1; par[st] = (v, p); dq.append(st)
    walk = [(0, 1)]
    while walk[-1] != (0, 0): walk.append(par[walk[-1]])
    cyc = [v for v, p in walk[:-1]]
    assert len(cyc) == 9 and len(set(cyc)) == 9, cyc
    rest = [v for v in range(n16) if v not in cyc]
    relabel = {old: new for new, old in enumerate(cyc + rest)}
    edges = sorted(tuple(sorted((relabel[u], relabel[v]))) for u in range(n16) for v in adj[u] if u < v)
    print("K_{16/7} relabelled with the induced 9-cycle first:", len(edges), "edges")
    T = Solver(name="cadical153", bootstrap_with=cl)
    eset = set(edges)
    assum = [e(u, v) if (u, v) in eset else -e(u, v) for (u, v) in eid]
    print("constraints (induced cycle, odd girth, edge count) accept K_{16/7}:", T.solve(assumptions=assum))
    print("homomorphism to C_9 found:", find_hom(edges))
    raise SystemExit
it = 0
blocks = []
while it < a.maxit:
    it += 1
    if not S.solve():
        print(f"UNSAT after {it - 1} blocking clauses ({time.time()-t0:.1f} s): every such graph maps to C_{C}", flush=True)
        if a.dump:
            with open(a.dump, "w") as f:
                f.write(f"p cnf {nxt - 1} {len(cl) + len(blocks)}\n")
                for c_ in cl + blocks: f.write(" ".join(map(str, c_)) + " 0\n")
            print(f"final CNF ({len(cl)} constraint clauses + {len(blocks)} blocking clauses, {nxt - 1} variables) written to {a.dump}", flush=True)
        break
    m = set(x for x in S.get_model() if 0 < x <= len(eid))
    edges = [(u, v) for (u, v) in eid if eid[(u, v)] in m]
    phi = find_hom(edges)
    if phi is None:
        print(f"COUNTEREXAMPLE (iteration {it}): graph with {len(edges)} edges and no homomorphism to C_{C}:", edges, flush=True)
        break
    lits = [e(u, v) for (u, v) in eid if not (u < C and v < C) and not adjlab(phi[u], phi[v])]
    S.add_clause(lits); blocks.append(lits)
    if it % 50 == 0 or it <= 5:
        c = sum(1 for (u, v) in eid if adjlab(phi[u], phi[v]))
        print(f"iteration {it}: graph with {len(edges)} edges, pullback of the improved labelling {c} edges, clause of {len(lits)} literals ({time.time()-t0:.1f} s)", flush=True)
else:
    print("iteration limit reached; no conclusion", flush=True)
