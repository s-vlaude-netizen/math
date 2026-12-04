"""Third description of the cube instances of oddcycle_c9_cubes.py (LEAN_PLAN.md, D.2), written from the specification in cube_spec.py and sharing with oddcycle_c9_cubes.build() nothing but the list of profiles:
  * base part: `cube_spec.explicit_cnf` without its eager odd cycles (one colour per pair, cycle pairs, pullback restriction, TOTALIZER cardinalities, optionally the implied pigeonhole clauses; no symmetry clauses);
  * walk part (new): "colour c has no closed walk of length L = M - 2 (odd)" for c = 1..k-1, by MEET IN THE MIDDLE instead of the layer-by-layer walk variables of build():
        A_1(u, v) = the pair {u, v} has colour c (no variable for u = v);   A_l(u, v) <= A_a(u, w) and A_b(w, v) for every w, where a = l // 2, b = l - a;
        forbidden: A_a(u, v) and A_b(v, u) for all ordered pairs (u, v), where a = L // 2, b = L - a  (L = 7: A_3 and A_4, built from A_2 = A_1 o A_1, A_3 = A_1 o A_2, A_4 = A_2 o A_2).
    Correct because a closed odd walk of length l <= L extends to a closed walk of length exactly L (go back and forth along an edge) and a closed odd walk contains an odd cycle of length <= its length;
    the auxiliary variables are implied by walks only in one direction (A true if a walk exists), which is enough for the forbidding clauses.
usage: python cube_mitm.py IDX [--M 9] [--k 4] [--N 17] [--timeout SEC] [--solver cadical153] [--no-pigeon] [--out FILE]
Solves the cube IDX of the real instance (or an analogue) with this encoding; UNSAT = the cube is infeasible.  A SAT answer is re-checked by cube_spec.violations and written out as a colouring."""
import argparse, itertools, os, sys, threading, time
import cube_spec as sp


def walk_clauses(N, k, M, var, top):
    """(clauses, new top): no closed walk of length L = M - 2 in the colours 1..k-1; auxiliary variables are numbered above `top`"""
    L = M - 2
    cl = []
    for c in range(1, k):
        A = {1: {(u, v): var(u, v, c) for u in range(N) for v in range(N) if u != v}}

        def get(l):
            nonlocal top
            if l in A: return A[l]
            a, b = l // 2, l - l // 2
            Aa, Ab = get(a), get(b)
            cur = {}
            for u in range(N):
                for v in range(N):
                    top += 1; cur[(u, v)] = top
            for u in range(N):
                for v in range(N):
                    for w in range(N):
                        if (u, w) in Aa and (w, v) in Ab:
                            cl.append([-Aa[(u, w)], -Ab[(w, v)], cur[(u, v)]])
            A[l] = cur
            return cur

        a, b = L // 2, L - L // 2
        Aa, Ab = get(a), get(b)
        for u in range(N):
            for v in range(N):
                if (u, v) in Aa and (v, u) in Ab:
                    cl.append([-Aa[(u, v)], -Ab[(v, u)]])
    return cl, top


def mitm_cnf(profile, k, N, M, pigeon=True):
    """returns (clauses, var, top) like cube_spec.explicit_cnf; var(u, v, c) is the variable 'pair {u, v} has colour c'"""
    cl, var, top = sp.explicit_cnf(profile, k, N, M, eager_up_to=1, pigeon=pigeon)
    wc, top = walk_clauses(N, k, M, var, top)
    return cl + wc, var, top


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("idx", type=int); ap.add_argument("--M", type=int, default=9); ap.add_argument("--k", type=int, default=4); ap.add_argument("--N", type=int, default=17)
    ap.add_argument("--timeout", type=float, default=0); ap.add_argument("--solver", default="cadical153"); ap.add_argument("--no-pigeon", action="store_true"); ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import oddcycle_c9_cubes as cc                          # only for the list of profiles (re-derived independently by check_profiles.py)
    from pysat.solvers import Solver
    k, N, M = a.k, a.N, a.M
    cc.configure(k, N, M)
    prof = cc.profiles()[a.idx]
    t0 = time.time()
    cl, var, top = mitm_cnf(prof, k, N, M, pigeon=not a.no_pigeon)
    print(f"cube {a.idx} profile {prof}: meet-in-the-middle CNF with {len(cl)} clauses, {top} variables{' (no pigeonhole clauses)' if a.no_pigeon else ''} ({time.time() - t0:.1f} s)", flush=True)
    s = Solver(name=a.solver, bootstrap_with=cl)
    if a.timeout:                  # CaDiCaL in python-sat cannot be interrupted: a watchdog thread ends the whole process
        def _fire():
            print(f"cube {a.idx}: TIMEOUT after {time.time() - t0:.0f} s", flush=True); os._exit(3)
        timer = threading.Timer(a.timeout, _fire); timer.daemon = True; timer.start()
    res = s.solve()
    if res is False:
        print(f"cube {a.idx}: UNSAT by the meet-in-the-middle encoding ({time.time() - t0:.0f} s)", flush=True); sys.exit(0)
    model = set(l for l in s.get_model() if l > 0)
    pairs = list(itertools.combinations(range(N), 2))
    asg = {(u, v): [c for c in range(k) if var(u, v, c) in model] for (u, v) in pairs}
    viol = sp.violations(asg, prof, k, N, M)
    print(f"cube {a.idx}: SAT; independent re-check of the specification: {'passes' if not viol else sorted(viol)} ({time.time() - t0:.0f} s)", flush=True)
    out = a.out or f"cube_mitm_{a.idx}_M{M}.txt"
    with open(out, "w") as f:
        for u in range(N): f.write("".join("." if u == v else str(asg[(min(u, v), max(u, v))][0]) for v in range(N)) + "\n")
    print(f"colouring written to {out} (check with verify_colouring.py)", flush=True)
