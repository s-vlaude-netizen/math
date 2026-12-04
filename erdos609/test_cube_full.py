"""Whole-instance test of oddcycle_c9_cubes.build() against the independent specification in cube_spec.py (an oracle that works by direct computation, and a second CNF with explicit odd cycles
and a different cardinality encoding), for ALL clause families: one colour per pair, cycle pairs, pullback restriction, odd closed walks, cardinalities, pigeonhole clauses.
(The symmetry-breaking clauses are tested separately by test_cube_symmetry.py; here sym=False.)

Part 1 (tiny analogues, complete): all solutions of build(), projected on the pair-colour variables, are enumerated and compared with all solutions of the independent CNF:
  (k, N, M) = (2, 5, 5), (3, 7, 7), (3, 9, 7) (the last has no solution since L(3) = 5: both CNFs must be unsatisfiable).
Part 2 (cells, exact): take a valid colouring (a solution of build() or of the independent CNF, found with random phases), free f of its 136 pairs (chosen from the families: cycle pairs, chords, colour-0 pairs, other pairs)
  and compare for ALL k^f completions the verdict of the oracle, of build() (assumptions) and of the independent CNF.  Analogues (3, 7, 5), (3, 9, 5) (implied clauses off: they would be invalid, L(2) = 5 > M - 2 = 3) and the calibration size (4, 17, 7).
Part 3 (sampled, N = 17, k = 4, M = 7 and M = 9): random edits of solutions (one to three pairs recoloured, a pair with two colours or none), sparse random colourings and subsets of pullbacks; all three verdicts must agree.
  M = 9 is the real instance: it has no solutions, so only the rejecting side is exercised there.
The tally shows which requirements the rejected assignments violated.
usage: python test_cube_full.py [--tiny] [--cells] [--sample] [--samples N] [--seed S] [--quick]   (no option: all parts)"""
import sys, itertools, random, argparse, time
import oddcycle_c9_cubes as cc
import cube_spec as sp
from pysat.solvers import Solver

PIGEON = "2^j + 1 vertices with only j colours"
ap = argparse.ArgumentParser()
ap.add_argument("--tiny", action="store_true"); ap.add_argument("--cells", action="store_true"); ap.add_argument("--sample", action="store_true")
ap.add_argument("--samples", type=int, default=300); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--quick", action="store_true")
ap.add_argument("--cnf2", choices=["explicit", "mitm"], default="explicit", help="which independent CNF is compared: cube_spec.explicit_cnf (odd cycles of length 3 and 5 only: complete for M <= 7) or cube_mitm.mitm_cnf (meet-in-the-middle walks: complete for every M)")
a = ap.parse_args()
if not (a.tiny or a.cells or a.sample): a.tiny = a.cells = a.sample = True


configure = cc.configure

if a.cnf2 == "mitm":
    import cube_mitm
    def second_cnf(prof, k, N, M): return cube_mitm.mitm_cnf(prof, k, N, M, pigeon=False)
else:
    def second_cnf(prof, k, N, M): return sp.explicit_cnf(prof, k, N, M)


def project(clauses, xvars):
    s = Solver(name="cadical153", bootstrap_with=list(clauses))
    out = set()
    while s.solve():
        m = s.get_model()
        sol = tuple(m[v - 1] > 0 for v in xvars)
        out.add(sol)
        s.add_clause([-v if t else v for v, t in zip(xvars, sol)])
    s.delete()
    return out


def solutions(clauses, xs, x, pairs, k, n, rng):
    """up to n different solutions (as {pair: [colours]}) of a CNF over the pair-colour variables xs, found with random phases"""
    s = Solver(name="cadical153", bootstrap_with=list(clauses))
    out = []
    nx = len(xs)
    for _ in range(n):
        s.set_phases([(1 if rng.random() < 0.25 else -1) * v for v in xs])
        if not s.solve(): break
        m = set(l for l in s.get_model() if 0 < l <= nx)
        out.append({(u, v): [c for c in range(k) if x(u, v, c) in m] for (u, v) in pairs})
        s.add_clause([-l for l in m])                         # block this colouring (every pair has exactly one colour, so the positive literals determine it)
    s.delete()
    return out


failures = 0
tally = {}

def verdicts(asg, prof, k, N, M, implied, S1, S2, x, pairs):
    viol = sp.violations(asg, prof, k, N, M)
    if not implied: viol.discard(PIGEON)
    o = not viol
    lits = [x(u, v, c) if c in asg[(u, v)] else -x(u, v, c) for (u, v) in pairs for c in range(k)]
    r1 = S1.solve(assumptions=lits)
    r2 = S2.solve(assumptions=lits) if S2 is not None else None
    # the independent CNF has no pigeonhole clauses (implied): compare it with the oracle without requirement (6)
    o2 = not (viol - {PIGEON}) if S2 is not None else None
    return viol, o, r1, r2, o2

if a.tiny:
    print("== part 0: instance constants of configure() against the specification", flush=True)
    for (k, N, M) in [(2, 5, 5), (3, 7, 5), (3, 8, 5), (3, 9, 5), (3, 9, 7), (4, 16, 7), (4, 17, 7), (4, 17, 9), (4, 18, 9), (5, 33, 9), (4, 17, 11)]:
        configure(k, N, M)
        want = sp.constants(k, N, M)
        got = {"L": cc.L, "CAP": cc.CAP, "MINE": cc.MINE, "AMAX": cc.AMAX}
        if got != want or (cc.k, cc.N, cc.M, cc.C) != (k, N, M, M):
            failures += 1; print(f"  MISMATCH for (k, N, M) = ({k}, {N}, {M}): configure() gives {got}, specification {want}")
    print("  constants checked for 11 combinations of (k, N, M)", flush=True)
    print("== part 1: complete comparison of the solution sets (tiny analogues)", flush=True)
    for (k, N, M) in [(2, 5, 5), (3, 7, 7), (3, 9, 7)]:
        configure(k, N, M)
        for prof in cc.profiles():
            cl, x, eid, lab = cc.build(prof, implied=(M >= 7), sym=False)
            assert lab == sp.labels(prof), "labels differ from the specification"
            cl2, var, top = second_cnf(prof, k, N, M)
            pairs = list(itertools.combinations(range(N), 2))
            assert all(x(u, v, c) == var(u, v, c) for (u, v) in pairs for c in range(k)), "variable layouts differ"
            xvars = [x(u, v, c) for (u, v) in pairs for c in range(k)]
            S1, S2 = project(cl, xvars), project(cl2, xvars)
            ok = S1 == S2
            bad_or = 0
            for sol in S1:
                asg = {e: [c for c in range(k) if sol[t * k + c]] for t, e in enumerate(pairs)}
                bad_or += bool(sp.violations(asg, prof, k, N, M) - ({PIGEON} if M < 7 else set()))
            print(f"  (k, N, M) = ({k}, {N}, {M}) profile {prof}: build() {len(S1)} solutions, independent CNF {len(S2)}, equal: {ok}; solutions rejected by the oracle: {bad_or}", flush=True)
            if not ok or bad_or: failures += 1

if a.cells:
    print("== part 2: exact comparison on cells around valid colourings", flush=True)
    rng = random.Random(a.seed)
    plan = [(3, 7, 5, False, 3, 40, 4), (3, 9, 5, False, 3, 40, 4), (4, 17, 7, True, 4, 30, 4)]   # (k, N, M, implied, number of profiles, cells per profile, free pairs)
    if a.quick: plan = [(3, 9, 5, False, 1, 15, 4), (4, 17, 7, True, 2, 10, 4)]
    for (k, N, M, implied, nprof, ncells, f) in plan:
        configure(k, N, M)
        profs = cc.profiles()
        pairs = list(itertools.combinations(range(N), 2))
        chosen = rng.sample(range(len(profs)), min(nprof, len(profs)))
        for idx in chosen:
            prof = profs[idx]; t0 = time.time()
            cl, x, eid, lab = cc.build(prof, implied=implied, sym=False)
            cl2, var, top = second_cnf(prof, k, N, M)
            xs = [x(u, v, c) for (u, v) in pairs for c in range(k)]
            seeds = solutions(cl, xs, x, pairs, k, 3, rng) + solutions(cl2, xs, x, pairs, k, 3, rng)
            if not seeds: print(f"  ({k}, {N}, {M}) profile {prof}: no solution (nothing to test)"); continue
            S1 = Solver(name="cadical153", bootstrap_with=cl); S2 = Solver(name="cadical153", bootstrap_with=cl2)
            cyc = [tuple(sorted((i, (i + 1) % M))) for i in range(M)]
            chord = [e for e in pairs if (lab[e[0]] - lab[e[1]]) % M not in (1, M - 1)]
            nvalid = 0; ntot = 0; bad = 0
            for _ in range(ncells):
                base = rng.choice(seeds)
                free = []
                while len(free) < f:
                    r = rng.random()
                    e = rng.choice(cyc) if r < 0.2 else rng.choice(chord) if r < 0.4 else rng.choice([e for e in pairs if base[e] == [0]]) if r < 0.6 else rng.choice(pairs)
                    if e not in free: free.append(e)
                for combo in itertools.product(range(k), repeat=f):
                    asg = dict(base)
                    for e, c in zip(free, combo): asg[e] = [c]
                    viol, o, r1, r2, o2 = verdicts(asg, prof, k, N, M, implied, S1, S2, x, pairs)
                    ntot += 1; nvalid += o
                    key = "valid" if o else "violates: " + "; ".join(sorted(viol))
                    tally[key] = tally.get(key, 0) + 1
                    if r1 != o or r2 != o2:
                        bad += 1
                        if bad <= 5: print(f"  MISMATCH ({k}, {N}, {M}) profile {prof}: oracle {o}, build() {r1}, independent CNF {r2}, violated {sorted(viol)}", flush=True)
            S1.delete(); S2.delete()
            failures += bad
            print(f"  (k, N, M) = ({k}, {N}, {M}) profile {prof}: {ncells} cells x {k}^{f} completions = {ntot} assignments, {nvalid} valid; mismatches {bad} ({time.time() - t0:.0f} s)", flush=True)

if a.sample:
    print("== part 3: sampled assignments at the real size (N = 17, k = 4)", flush=True)
    rng = random.Random(a.seed + 1)
    k, N = 4, 17
    pairs = list(itertools.combinations(range(N), 2))
    configs = [(7, [0, 5, 12, 20, 37]), (9, [0, 10, 20])]
    if a.quick: configs = [(7, [5, 20]), (9, [20])]
    for (M, idxs) in configs:
        configure(k, N, M)
        profs = cc.profiles()
        for idx in idxs:
            prof = profs[idx]; t0 = time.time()
            cl, x, eid, lab = cc.build(prof, implied=True, sym=False)
            assert lab == sp.labels(prof)
            S1 = Solver(name="cadical153", bootstrap_with=cl)
            explicit = (M == 7) or a.cnf2 == "mitm"                   # the explicit CNF has no 7-cycle clauses: complete only for M <= 7; the meet-in-the-middle CNF is complete for every M
            S2 = None
            xs = [x(u, v, c) for (u, v) in pairs for c in range(k)]
            seeds = []
            if explicit:
                cl2, var, top = second_cnf(prof, k, N, M)
                S2 = Solver(name="cadical153", bootstrap_with=cl2)
                nseed = max(3, a.samples // 40)
                if M == 7:                                                # the real instance (M = 9) has no solutions, and finding that out takes minutes: no seeds there
                    seeds = solutions(cl2, xs, x, pairs, k, nseed, rng) + solutions(cl, xs, x, pairs, k, nseed, rng)
            samples = [("solution", g) for g in seeds]
            for base in seeds:
                for _ in range(max(2, a.samples // 12)):                  # random edits of a solution
                    asg = {e: list(cs) for e, cs in base.items()}
                    for _ in range(rng.choice([1, 1, 2, 3])):
                        e = rng.choice(pairs); r = rng.random()
                        if r < 0.8: asg[e] = [rng.randrange(k)]
                        elif r < 0.9: asg[e] = sorted(set(asg[e]) | {rng.randrange(k)})
                        else: asg[e] = []
                    samples.append(("edit of a solution", asg))
            for it in range(a.samples):                                  # sparse random colourings and subsets of pullbacks (as in test_cube_walk.py)
                col = {}
                if it % 2 == 0:
                    qs = [0.0] + [rng.choice([0.03, 0.05, 0.08, 0.12, 0.18]) for _ in range(k - 1)]
                    for e in pairs:
                        c = 0
                        for c2 in range(1, k):
                            if rng.random() < qs[c2]: c = c2; break
                        col[e] = [c]
                else:
                    for e in pairs: col[e] = [0]
                    for c2 in range(1, k):
                        phi = [rng.randrange(M) for _ in range(N)]
                        dens = rng.choice([0.5, 0.7, 0.9])
                        for (u, v) in pairs:
                            if col[(u, v)] == [0] and (phi[u] - phi[v]) % M in (1, M - 1) and rng.random() < dens: col[(u, v)] = [c2]
                samples.append(("random colouring", col))
            bad = 0; nvalid = 0
            for (src, asg) in samples:
                viol, o, r1, r2, o2 = verdicts(asg, prof, k, N, M, True, S1, S2, x, pairs)
                nvalid += o
                key = "valid" if o else "violates: " + "; ".join(sorted(viol))
                tally[key] = tally.get(key, 0) + 1
                if r1 != o or (explicit and r2 != o2):
                    bad += 1
                    print(f"  MISMATCH (M = {M}, profile {idx}, {src}): oracle {o}, build() {r1}, independent CNF {r2}, violated: {sorted(viol)}", flush=True)
            failures += bad
            print(f"  M = {M}, profile {idx} {prof}: {len(samples)} assignments ({nvalid} valid), mismatches {bad} ({time.time() - t0:.0f} s)", flush=True)
            S1.delete()
            if S2 is not None: S2.delete()
if tally:
    print("requirements violated by the assignments of parts 2 and 3 (as sets of violated requirements), counts:")
    for key, n in sorted(tally.items(), key=lambda t: -t[1])[:40]: print(f"  {n:7d}  {key}")
print("ALL CONSISTENT" if failures == 0 else f"{failures} MISMATCHES")
sys.exit(0 if failures == 0 else 1)
