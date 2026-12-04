"""Erdős 609, k = 4, L = 7: the case split of oddcycle_c9.py refined by the fibre profile of the largest colour class (cubes).

Suppose a 4-colouring of K_17 has no monochromatic odd cycle of length <= 7.  Let colour 0 be a largest class.  Then (README.md, items 1-3 and the Caccetta-Jia bound)
  * |E_0| >= 34, every class has <= 41 edges, G_0 has shortest odd cycle exactly 9, hence an induced 9-cycle; call its vertices 0..8 (in cyclic order),
  * alpha(G_0) <= 8 (pigeonhole lemma),
  * lemma (lemma_hom_cegar.py, UNSAT after 7993 clauses; also with alpha <= 8: 2552 clauses): every graph on 17 vertices with an induced 9-cycle, odd girth >= 9 and >= 34 edges has a
    homomorphism phi to C_9 which is the identity on the cycle.
So G_0 is a subgraph of the pullback P_phi (pairs whose labels are adjacent in C_9).  Let n_a = |phi^{-1}(a)| >= 1 (the cycle vertex a has label a) and c = sum_a n_a n_{a+1} = |P_phi|.
Then 34 <= |E_0| <= c <= 41 (P_phi has odd girth >= 9 and is non-bipartite), and for every independent set I of C_9 the vertices with labels in I are pairwise non-adjacent in P_phi, so they are pairs of
colours 1..3 only: at most 8 of them (L(3) = 5).  Up to the dihedral group (rotating/reflecting the cycle and the labels together) there are 21 such profiles (n_0..n_8).
Cube = profile.  Instance: cycle vertices 0..8 have labels 0..8; the 8 other vertices get the remaining labels in sorted order; cycle edges have colour 0, pairs with non-adjacent labels
(chords included) are not colour 0; colours 1..3 have no odd closed walk of length <= 7 (colour 0 needs none: it is a subgraph of a pullback of C_9); |E_0| >= 34, |E_c| <= 41; pigeonhole clauses;
lex-leader symmetry breaking (outside vertices with equal labels, colours 1..3).
SAT of any cube => 4-colouring of K_17 with odd girth >= 9 in every class (L(4) >= 9; check with verify_colouring.py); all 21 cubes UNSAT => L(4) = 7.
Calibrations: --M 7 (L = 5, 38 profiles, all SAT); --k 3 --N 9 --M 5 (L = 3: SAT) and --k 3 --N 9 --M 7 (L = 5: one profile, UNSAT as L(3) = 5).  For other k, N the constants are
set from the options: class bound N-1+floor((N-M+2)^2/4), minimum size ceil(C(N,2)/k) of the largest class, 2^(k-1) for the vertices of an independent set of the pullback
(valid when L(k-1) <= M-2, i.e. L(k-1) is below the odd girth tested; and the lemma of lemma_hom_cegar.py is only known for the default k = 4, N = 17, M = 9).
usage: python oddcycle_c9_cubes.py [--k 4] [--N 17] [--M 9] --list | --run IDX... [--solver S] [--timeout SEC] [--out FILE] | --all"""
import argparse, itertools, time, sys, threading
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

k, N, L, C = 4, 17, 7, 9
M = 9
CAP = 41                      # N-1+floor((N-M+2)^2/4) for M = 9; set from --M in main
MINE = 34                     # ceil(C(N,2)/k): the largest class has at least this many edges
AMAX = 8                      # 2^(k-1): the vertices of an independent set of the pullback use only k-1 colours

def configure(k_, N_, M_):
    """set the instance constants for k colours, N vertices and odd girth M (the defaults above are configure(4, 17, 9)); also called by the tests"""
    global k, N, M, C, L, CAP, MINE, AMAX
    k, N = k_, N_
    M = C = M_; L = M - 2; CAP = N - 1 + (N - M + 2) ** 2 // 4; MINE = -(-(N * (N - 1) // 2) // k); AMAX = 2 ** (k - 1)

def profiles():
    def comps(total, parts):
        if parts == 1:
            yield (total,); return
        for first in range(1, total - parts + 2):
            for rest in comps(total - first, parts - 1): yield (first,) + rest
    indep = [S for r in range(1, M // 2 + 1) for S in itertools.combinations(range(M), r) if all((b - a) % M not in (1, M - 1) for a, b in itertools.combinations(S, 2))]
    def canon(p):
        best = None
        for s in range(M):
            q = p[s:] + p[:s]
            for t in (q, q[::-1]):
                if best is None or t > best: best = t
        return best
    seen = set()
    for p in comps(N, M):
        c = sum(p[a] * p[(a + 1) % M] for a in range(M))
        if c < MINE or c > CAP: continue
        if any(sum(p[a] for a in S) > AMAX for S in indep): continue
        seen.add(canon(p))
    return sorted(seen, key=lambda p: (-sum(p[a] * p[(a + 1) % M] for a in range(M)), p))

def build(profile, implied=True, sym=True):
    lab = list(range(C))
    for a in range(M): lab += [a] * (profile[a] - 1)
    assert len(lab) == N
    adjlab = lambda u, v: (lab[u] - lab[v]) % M in (1, M - 1)
    eid = {}
    for u, v in itertools.combinations(range(N), 2): eid[(u, v)] = len(eid)
    cells = list(eid)
    def x(u, v, c):
        if u > v: u, v = v, u
        return 1 + eid[(u, v)] * k + c
    nxt = [len(eid) * k + 1]
    def new():
        nxt[0] += 1; return nxt[0] - 1
    W = {}
    def w(c, l, u, v):
        key = (c, l, u, v) if u <= v else (c, l, v, u)
        if key not in W: W[key] = new()
        return W[key]
    cl = []
    for (u, v) in eid:
        cl.append([x(u, v, c) for c in range(k)])
        for c1 in range(k):
            for c2 in range(c1 + 1, k): cl.append([-x(u, v, c1), -x(u, v, c2)])
    for c in range(1, k):                                   # walk encoding for colours 1..3
        for (u, v) in eid: cl.append([-x(u, v, c), w(c, 1, u, v)])
        for l in range(1, L):
            for u in range(N):
                for v in range(N):
                    for t in range(N):
                        if t == v: continue
                        cl.append([-w(c, l, u, v), -x(v, t, c), w(c, l + 1, u, t)])
        for l in range(3, L + 1, 2):
            for u in range(N): cl.append([-w(c, l, u, u)])
    for (u, v) in eid:                                      # colour 0 only on pullback pairs; cycle edges colour 0
        if not adjlab(u, v): cl.append([-x(u, v, 0)])
    for i in range(C):
        cl.append([x(i, (i + 1) % C, 0)])
    if implied:
        KNOWN = {1: 3, 2: 5, 3: 5}
        for j in range(1, k):
            for S in itertools.combinations(range(N), 2 ** j + 1):
                pairs = list(itertools.combinations(S, 2))
                for J in itertools.combinations(range(k), j):
                    rest = [c for c in range(k) if c not in J]
                    cl.append([x(u, v, c) for (u, v) in pairs for c in rest])
    enc = CardEnc.atleast(lits=[x(u, v, 0) for (u, v) in eid], bound=MINE, top_id=nxt[0], encoding=EncType.seqcounter)
    cl.extend(enc.clauses); nxt[0] = max(nxt[0], enc.nv + 1)
    for c in range(1, k):
        enc = CardEnc.atmost(lits=[x(u, v, c) for (u, v) in eid], bound=CAP, top_id=nxt[0], encoding=EncType.seqcounter)
        cl.extend(enc.clauses); nxt[0] = max(nxt[0], enc.nv + 1)
    def lex_leader(sigma, pi):
        inv_pi = [0] * k
        for c in range(k): inv_pi[pi[c]] = c
        prev = None
        for (u, v) in cells:
            su, sv = sigma[u], sigma[v]
            if (min(su, sv), max(su, sv)) == (u, v) and pi == list(range(k)): continue
            for hi in range(k):
                for lo in range(hi): cl.append(([-prev] if prev else []) + [-x(u, v, hi), -x(su, sv, inv_pi[lo])])
            eq = new()
            for c in range(k): cl.append(([-prev] if prev else []) + [-x(u, v, c), -x(su, sv, inv_pi[c]), eq])
            prev = eq
    ident_v = list(range(N)); ident_c = list(range(k))
    if sym:                                                 # the symmetry-breaking clauses come last (test_cube_symmetry.py relies on that)
        for i, j in itertools.combinations(range(C, N), 2):
            if lab[i] == lab[j]:
                s = ident_v[:]; s[i], s[j] = j, i
                lex_leader(s, ident_c)
        for c in range(1, k - 1):
            pc = ident_c[:]; pc[c], pc[c + 1] = c + 1, c
            lex_leader(ident_v, pc)
    return cl, x, eid, lab

def solve_profile(profile, solver_name, timeout, out, sym=True):
    t0 = time.time()
    cl, x, eid, lab = build(profile, sym=sym)
    c0 = sum(profile[a] * profile[(a + 1) % M] for a in range(M))
    print(f"profile {profile} (pullback size {c0}): {len(cl)} clauses ({time.time()-t0:.1f} s)", flush=True)
    s = Solver(name=solver_name, bootstrap_with=cl)
    if timeout:
        timer = threading.Timer(timeout, lambda: s.interrupt()); timer.start()
        res = s.solve_limited(expect_interrupt=True)
        timer.cancel()
    else:
        res = s.solve()
    status = "SAT" if res else ("UNSAT" if res is False else "TIMEOUT")
    print(f"profile {profile} (pullback size {c0}): {status} ({time.time() - t0:.1f} s)", flush=True)
    if res:
        m = set(v for v in s.get_model() if v > 0)
        col = [[-1] * N for _ in range(N)]
        for (u, v), e in eid.items():
            for c in range(k):
                if x(u, v, c) in m: col[u][v] = col[v][u] = c
        fn = out or f"c9cube_{'_'.join(map(str, profile))}.txt"
        with open(fn, "w") as f:
            for i in range(N): f.write("".join("." if i == j else str(col[i][j]) for j in range(N)) + "\n")
        print("colouring written to", fn, "(check with verify_colouring.py)", flush=True)
    return status

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true"); ap.add_argument("--run", type=int, nargs="*", default=None); ap.add_argument("--all", action="store_true")
    ap.add_argument("--solver", default="cadical153"); ap.add_argument("--timeout", type=float, default=0); ap.add_argument("--out", default=None)
    ap.add_argument("--k", type=int, default=4); ap.add_argument("--N", type=int, default=17); ap.add_argument("--nosym", action="store_true", help="omit the lex-leader clauses (robustness check)")
    ap.add_argument("--M", type=int, default=9, help="odd girth / cycle length (9 = the real instance; 7 = calibration with L = 5, where solutions exist)")
    a = ap.parse_args()
    configure(a.k, a.N, a.M)
    P = profiles()
    if a.list:
        for i, p in enumerate(P): print(i, p, sum(p[x] * p[(x + 1) % M] for x in range(M)))
    elif a.run is not None:
        res = {}
        for i in a.run: res[i] = solve_profile(P[i], a.solver, a.timeout, a.out, not a.nosym)
        print("summary:", res, flush=True)
    elif a.all:
        res = {}
        for i, p in enumerate(P): res[i] = solve_profile(p, a.solver, a.timeout, a.out, not a.nosym)
        print("summary:", res, flush=True)
