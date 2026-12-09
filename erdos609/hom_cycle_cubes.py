"""Pullback version of L(4) >= 9, split into cubes by the fibre profile of the best coordinate (k = 4, n = 17, m = 9).

Question: are there 17 vectors in Z_9^4, any two differing by +-1 in some coordinate?  (Equivalently: a 4-colouring of K_17 each class of which maps homomorphically to C_9;
this is a special case of "no monochromatic odd cycle of length <= 7", see README.md items 6 and 12.  SAT would give L(4) >= 9; UNSAT only kills this special case.)

Facts used (all with the caveats in README.md):
  * every coordinate uses all 9 labels (else the pullback of C_9 in that coordinate is bipartite; the pigeonhole lemma then gives a contradiction, using L(1)=3, L(2)=L(3)=5),
  * coordinate i covers c_i = sum_a n_a n_{a+1} pairs (n_a = number of vectors with label a); the pullback is non-bipartite with odd girth >= 9, so c_i <= 41 (Caccetta-Jia / SAT),
  * sum_i c_i >= 136 (every pair is covered), so some coordinate has c >= 34; take it as coordinate 0 (all other coordinates then have c_i <= c_0),
  * the vectors with labels in an independent set of C_9 in coordinate 0 are pairwise not covered by coordinate 0, hence form a 3-dimensional configuration: at most a_3 = 8 of them
    (Delsarte LP bound 8.795 and SAT (9,3,9) UNSAT).
Up to the dihedral group of coordinate 0 this leaves 21 profiles (n_0..n_8).  For each profile the labels of coordinate 0 are fixed (vertices sorted by label); the other three coordinates are
SAT variables with: vertex 0 (in fibre 0) is the origin of coordinates 1..3, rows within a fibre strictly increasing (lexicographically), first nonzero entry of each column <= 4 (reflections),
adjacent column swaps among coordinates 1..3, every label used, every coordinate covers at most c_0 pairs.
usage: python hom_cycle_cubes.py --list | --run IDX [--solver NAME] [--timeout S] | --all [--timeout S]"""
import sys, itertools, time, argparse
from pysat.solvers import Solver
from pysat.card import CardEnc, EncType

n, k, m, AMAX = 17, 4, 9, 8      # AMAX = largest (k-1)-dimensional configuration (a_3 = 8 for C_9); overridden by --n --k --m --amax

def profiles():
    def comps(total, parts):
        if parts == 1:
            yield (total,); return
        for first in range(1, total - parts + 2):
            for rest in comps(total - first, parts - 1): yield (first,) + rest
    indep = [S for r in range(1, m // 2 + 1) for S in itertools.combinations(range(m), r) if all((b - a) % m not in (1, m - 1) for a, b in itertools.combinations(S, 2))]
    def canon(p):
        best = None
        for s in range(m):
            q = p[s:] + p[:s]
            for t in (q, q[::-1]):
                if best is None or t > best: best = t
        return best
    seen = set()
    for p in comps(n, m):
        c = sum(p[a] * p[(a + 1) % m] for a in range(m))
        if c < -(-(n * (n - 1) // 2) // k) or c > n - 1 + (n - m + 2) ** 2 // 4: continue
        if any(sum(p[a] for a in S) > AMAX for S in indep): continue
        seen.add(canon(p))
    return sorted(seen, key=lambda p: (-sum(p[a] * p[(a + 1) % m] for a in range(m)), p))

def solve_profile(profile, solver_name, timeout, out=None):
    t0 = time.time()
    c0 = sum(profile[a] * profile[(a + 1) % m] for a in range(m))
    lab0 = []
    for a, cnt_ in enumerate(profile): lab0 += [a] * cnt_
    assert len(lab0) == n
    cnt = 0
    def new():
        nonlocal cnt; cnt += 1; return cnt
    cols = list(range(1, k))
    X = {(v, c, r): new() for v in range(1, n) for c in cols for r in range(m)}
    cl = []
    for v in range(1, n):
        for c in cols:
            cl.append([X[v, c, r] for r in range(m)])
            for r1, r2 in itertools.combinations(range(m), 2): cl.append([-X[v, c, r1], -X[v, c, r2]])
    A = {}
    for v in range(1, n):
        for c in cols:
            y = new(); A[0, v, c] = y
            cl.append([-y, X[v, c, 1], X[v, c, m - 1]]); cl.append([-X[v, c, 1], y]); cl.append([-X[v, c, m - 1], y])
    for u, v in itertools.combinations(range(1, n), 2):
        for c in cols:
            y = new(); A[u, v, c] = y
            for r in range(m):
                cl.append([-y, -X[u, c, r], X[v, c, (r + 1) % m], X[v, c, (r - 1) % m]])
                cl.append([-X[u, c, r], -X[v, c, (r + 1) % m], y]); cl.append([-X[u, c, r], -X[v, c, (r - 1) % m], y])
    for u, v in itertools.combinations(range(n), 2):
        if (lab0[u] - lab0[v]) % m in (1, m - 1): continue          # covered by coordinate 0
        cl.append([A[u, v, c] for c in cols])
    for c in cols:                                                  # every label used
        for r in range(1, m): cl.append([X[v, c, r] for v in range(1, n)])
    def lex_less_eq(seq_a, seq_b, strict=False):
        nonlocal cnt
        prev = None
        for t, (P, Q) in enumerate(zip(seq_a, seq_b)):
            for hi in range(m):
                for lo in range(hi): cl.append(([-prev] if prev else []) + [-P[hi], -Q[lo]])
            if t == len(seq_a) - 1 and not strict: break
            eq = new()
            for r in range(m): cl.append(([-prev] if prev else []) + [-P[r], -Q[r], eq])
            prev = eq
        if strict: cl.append([-prev])
    row = lambda v: [[X[v, c, r] for r in range(m)] for c in cols]
    for v in range(1, n - 1):
        if lab0[v] == lab0[v + 1]: lex_less_eq(row(v), row(v + 1), strict=True)
    for c in cols:
        for v in range(1, n):
            for r in range(m // 2 + 1, m): cl.append([-X[v, c, r]] + [-X[u, c, 0] for u in range(1, v)])
    for c in range(1, k - 1):
        lex_less_eq([[X[v, c, r] for r in range(m)] for v in range(1, n)], [[X[v, c + 1, r] for r in range(m)] for v in range(1, n)])
    for c in cols:                                                  # coverage cap
        lits = [A[key] for key in A if key[2] == c]
        enc = CardEnc.atmost(lits=lits, bound=c0, top_id=cnt, encoding=EncType.seqcounter)
        cl.extend(enc.clauses); cnt = max(cnt, enc.nv)
    s = Solver(name=solver_name, bootstrap_with=cl)
    if timeout:
        import threading
        timer = threading.Timer(timeout, lambda: s.interrupt()); timer.start()
        res = s.solve_limited(expect_interrupt=True)
        timer.cancel()
    else:
        res = s.solve()
    status = "SAT" if res else ("UNSAT" if res is False else "TIMEOUT")
    print(f"profile {profile} (c0 = {c0}): {status} ({time.time() - t0:.1f} s; {cnt} variables, {len(cl)} clauses)", flush=True)
    if res:
        mod = set(l for l in s.get_model() if l > 0)
        vec = [[lab0[0]] + [0] * (k - 1)] + [[lab0[v]] + [next(r for r in range(m) if X[v, c, r] in mod) for c in cols] for v in range(1, n)]
        ok = all(any(((vec[u][i] - vec[v][i]) % m) in (1, m - 1) for i in range(k)) for u, v in itertools.combinations(range(n), 2))
        print("vectors:", vec); print("independent re-check of the pairwise condition:", ok, flush=True)
        if out:
            with open(out, "w") as f:
                f.write(f"# {n} vectors in Z_{m}^{k}, any two differ by +-1 in some coordinate\n")
                for p in vec: f.write(" ".join(map(str, p)) + "\n")
    return status

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true"); ap.add_argument("--run", type=int, default=None); ap.add_argument("--all", action="store_true")
    ap.add_argument("--solver", default="cadical153"); ap.add_argument("--timeout", type=float, default=0); ap.add_argument("--out", default=None)
    ap.add_argument("--n", type=int, default=17); ap.add_argument("--k", type=int, default=4); ap.add_argument("--m", type=int, default=9); ap.add_argument("--amax", type=int, default=8)
    a = ap.parse_args()
    n, k, m, AMAX = a.n, a.k, a.m, a.amax
    P = profiles()
    if a.list:
        for i, p in enumerate(P): print(i, p, sum(p[x] * p[(x + 1) % m] for x in range(m)))
    elif a.run is not None:
        solve_profile(P[a.run], a.solver, a.timeout, a.out)
    elif a.all:
        res = {}
        for i, p in enumerate(P): res[i] = solve_profile(p, a.solver, a.timeout, a.out)
        print("summary:", res)
