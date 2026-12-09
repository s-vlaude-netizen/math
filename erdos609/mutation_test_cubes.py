"""Mutation testing of the cube generator oddcycle_c9_cubes.py (LEAN_PLAN.md, D.1).

For every mutant, one small change is made to the source of oddcycle_c9_cubes.py (in a temporary copy of this directory's scripts), and a battery of tests is run against the mutated module.
A mutant is KILLED if some test fails (wrong answer, mismatch, assertion, crash, timeout); it SURVIVES if the whole battery passes.
Each mutant is classified by what it does to the set of solutions of the instance:
  over   removes valid solutions of the specification (such a bug could produce a false UNSAT: the dangerous kind)
  under  admits assignments that violate the specification (cannot make an UNSAT answer wrong, but would be a wrong encoding)
  equiv  does not change the set of solutions (redundant clauses dropped or weakened, other encodings of the same constraint, symmetric rewrites): survival is expected and fine
  other  changes the instance in some other way (e.g. a different cube)
The battery (cheap tests first; the run of a mutant stops at the first test that fails):
  profiles   check_profiles.py --cli, --M 7 --cli: the case list on the command line against the independent enumeration
  calib      the runner's own command line: (k, N, M) = (3, 9, 5): 3 profiles SAT; (3, 9, 7): UNSAT; (4, 17, 7): 3 profiles SAT with the symmetry clauses
  full       test_cube_full.py --quick (constants, tiny analogues, cells, samples; oracle and an independent CNF against build())
  walk, card, sym   the slice tests test_cube_walk.py, test_cube_cardinality.py, test_cube_symmetry.py
usage: python mutation_test_cubes.py [--only ID ...] [--baseline-only] [--list]"""
import os, sys, shutil, subprocess, tempfile, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["oddcycle_c9_cubes.py", "cube_spec.py", "check_profiles.py", "test_cube_walk.py", "test_cube_cardinality.py", "test_cube_symmetry.py", "test_cube_full.py"]
PY = sys.executable

BATTERY = [
    ("profiles", ["check_profiles.py", "--cli"], "AGREE", 60),
    ("profiles M=7", ["check_profiles.py", "--cli", "--M", "7"], "AGREE", 60),
    ("calib k=3 M=5", ["oddcycle_c9_cubes.py", "--k", "3", "--N", "9", "--M", "5", "--run", "0", "1", "2"], "summary: {0: 'SAT', 1: 'SAT', 2: 'SAT'}", 120),
    ("calib k=3 M=7", ["oddcycle_c9_cubes.py", "--k", "3", "--N", "9", "--M", "7", "--run", "0"], "summary: {0: 'UNSAT'}", 120),
    ("calib k=4 M=7", ["oddcycle_c9_cubes.py", "--M", "7", "--run", "0", "20", "37", "--timeout", "150", "--out", os.devnull], "summary: {0: 'SAT', 20: 'SAT', 37: 'SAT'}", 450),
    ("full", ["test_cube_full.py", "--quick"], "ALL CONSISTENT", 600),
    ("walk", ["test_cube_walk.py", "60"], "ALL CONSISTENT", 300),
    ("card", ["test_cube_cardinality.py", "60"], "ALL CONSISTENT", 300),
    ("sym", ["test_cube_symmetry.py", "20", "--samples", "40"], "ALL CONSISTENT", 300),
]

# (id, kind, description, old text, new text); `old` must occur exactly once in the source
MUTANTS = [
    ("labels", "other", "outside vertices get the labels shifted by one", "for a in range(M): lab += [a] * (profile[a] - 1)", "for a in range(M): lab += [(a + 1) % M] * (profile[a] - 1)"),
    ("adj_asym", "other", "label adjacency asymmetric: differences +-1 -> 1 or -2", "(lab[u] - lab[v]) % M in (1, M - 1)", "(lab[u] - lab[v]) % M in (1, M - 2)"),
    ("adj_equal", "under", "colour 0 also allowed on pairs with equal labels", "(lab[u] - lab[v]) % M in (1, M - 1)", "(lab[u] - lab[v]) % M in (0, 1, M - 1)"),
    ("adj_narrow", "over", "colour 0 allowed only for label difference +1", "(lab[u] - lab[v]) % M in (1, M - 1)", "(lab[u] - lab[v]) % M in (1,)"),
    ("cycle_edge", "over", "cycle pairs (i, i+2) forced to colour 0 instead of (i, i+1)", "cl.append([x(i, (i + 1) % C, 0)])", "cl.append([x(i, (i + 2) % C, 0)])"),
    ("cycle_edge_drop", "under", "cycle pairs no longer forced to colour 0", "cl.append([x(i, (i + 1) % C, 0)])", "pass"),
    ("alo_short", "over", "at-least-one-colour clause over colours 0..k-2 only", "cl.append([x(u, v, c) for c in range(k)])", "cl.append([x(u, v, c) for c in range(k - 1)])"),
    ("alo_drop", "under", "at-least-one-colour clause dropped", "cl.append([x(u, v, c) for c in range(k)])", "pass"),
    ("amo_gap", "under", "at-most-one-colour clauses skip neighbouring colours", "for c2 in range(c1 + 1, k): cl.append([-x(u, v, c1), -x(u, v, c2)])", "for c2 in range(c1 + 2, k): cl.append([-x(u, v, c1), -x(u, v, c2)])"),
    ("walk_len", "under", "walk propagation one step short (closed walks of length L never derived)", "for l in range(1, L):", "for l in range(1, L - 1):"),
    ("closed_short", "under", "closed odd walks forbidden only up to length L-2", "for l in range(3, L + 1, 2):\n            for u in range(N): cl.append([-w(c, l, u, u)])", "for l in range(3, L, 2):\n            for u in range(N): cl.append([-w(c, l, u, u)])"),
    ("closed_no3", "under", "triangles (closed walks of length 3) not forbidden", "for l in range(3, L + 1, 2):\n            for u in range(N): cl.append([-w(c, l, u, u)])", "for l in range(5, L + 1, 2):\n            for u in range(N): cl.append([-w(c, l, u, u)])"),
    ("walk_back", "under", "walk step excludes returning to the start instead of staying put", "                        if t == v: continue\n                        cl.append([-w(c, l, u, v), -x(v, t, c), w(c, l + 1, u, t)])", "                        if t == u: continue\n                        cl.append([-w(c, l, u, v), -x(v, t, c), w(c, l + 1, u, t)])"),
    ("walk_start", "other", "first step of a walk counted as length 2", "cl.append([-x(u, v, c), w(c, 1, u, v)])", "cl.append([-x(u, v, c), w(c, 2, u, v)])"),
    ("walk_colours", "under", "walk constraint for colours 1..k-2 only", "for c in range(1, k):                                   # walk encoding for colours 1..3", "for c in range(1, k - 1):                                   # walk encoding for colours 1..3"),
    ("walk_col0", "equiv", "walk constraint also for colour 0 (redundant: colour 0 lies in a pullback of C_M)", "for c in range(1, k):                                   # walk encoding for colours 1..3", "for c in range(0, k):                                   # walk encoding for colours 1..3"),
    ("pullback_drop", "under", "pullback restriction of colour 0 dropped", "if not adjlab(u, v): cl.append([-x(u, v, 0)])", "if False: cl.append([-x(u, v, 0)])"),
    ("pig_j", "equiv", "pigeonhole clauses for j = 1 dropped (implied)", "        for j in range(1, k):\n            for S in itertools.combinations(range(N), 2 ** j + 1):", "        for j in range(2, k):\n            for S in itertools.combinations(range(N), 2 ** j + 1):"),
    ("pig_rest", "over", "pigeonhole clause over the colours IN J instead of outside", "rest = [c for c in range(k) if c not in J]", "rest = [c for c in range(k) if c in J]"),
    ("pig_size", "over", "pigeonhole sets of size 2^j instead of 2^j + 1", "for S in itertools.combinations(range(N), 2 ** j + 1):", "for S in itertools.combinations(range(N), 2 ** j):"),
    ("pig_size_up", "equiv", "pigeonhole sets of size 2^j + 2 (weaker, still implied)", "for S in itertools.combinations(range(N), 2 ** j + 1):", "for S in itertools.combinations(range(N), 2 ** j + 2):"),
    ("pig_J", "over", "pigeonhole: j + 1 excluded colours instead of j", "for J in itertools.combinations(range(k), j):", "for J in itertools.combinations(range(k), j + 1):"),
    ("mine_up", "over", "at least MINE + 1 pairs of colour 0", "bound=MINE,", "bound=MINE + 1,"),
    ("mine_down", "under", "at least MINE - 1 pairs of colour 0", "bound=MINE,", "bound=MINE - 1,"),
    ("cap_down", "over", "at most CAP - 1 pairs per colour 1..k-1", "bound=CAP,", "bound=CAP - 1,"),
    ("cap_up", "under", "at most CAP + 1 pairs per colour 1..k-1", "bound=CAP,", "bound=CAP + 1,"),
    ("card_swap", "other", "at-least constraint on colour 0 replaced by an at-most", "enc = CardEnc.atleast(lits=[x(u, v, 0) for (u, v) in eid]", "enc = CardEnc.atmost(lits=[x(u, v, 0) for (u, v) in eid]"),
    ("card_colour", "over", "the at-least constraint counts colour 1 instead of colour 0", "enc = CardEnc.atleast(lits=[x(u, v, 0) for (u, v) in eid]", "enc = CardEnc.atleast(lits=[x(u, v, 1) for (u, v) in eid]"),
    ("card_range", "under", "at-most constraint for colours 1..k-2 only", "    for c in range(1, k):\n        enc = CardEnc.atmost(", "    for c in range(1, k - 1):\n        enc = CardEnc.atmost("),
    ("card_enc", "equiv", "at-least constraint with a totalizer instead of a sequential counter", "enc = CardEnc.atleast(lits=[x(u, v, 0) for (u, v) in eid], bound=MINE, top_id=nxt[0], encoding=EncType.seqcounter)", "enc = CardEnc.atleast(lits=[x(u, v, 0) for (u, v) in eid], bound=MINE, top_id=nxt[0], encoding=EncType.totalizer)"),
    ("sym_order", "equiv", "lex-leader comparison reversed (lex-max leader: sound, but not the specified order)", "for lo in range(hi): cl.append(([-prev] if prev else []) + [-x(u, v, hi), -x(su, sv, inv_pi[lo])])", "for lo in range(hi): cl.append(([-prev] if prev else []) + [-x(u, v, lo), -x(su, sv, inv_pi[hi])])"),
    ("sym_labels", "over", "vertex swaps also for outside vertices with different labels", "            if lab[i] == lab[j]:", "            if True:"),
    ("sym_colour0", "over", "colour swaps also exchange colour 0 and colour 1", "        for c in range(1, k - 1):\n            pc = ident_c[:]", "        for c in range(0, k - 1):\n            pc = ident_c[:]"),
    ("sym_skip", "equiv", "cells fixed by the permutation no longer skipped", "if (min(su, sv), max(su, sv)) == (u, v) and pi == list(range(k)): continue", "if False: continue"),
    ("sym_eq", "over", "equality literal dropped from the lex-leader chain", "[-x(u, v, c), -x(su, sv, inv_pi[c]), eq])", "[-x(u, v, c), -x(su, sv, inv_pi[c])])"),
    ("sym_chain", "over", "lex-leader chain broken (every cell compared on its own)", "            prev = eq\n    ident_v", "            prev = None\n    ident_v"),
    ("sym_inv", "equiv", "inverse colour permutation replaced by the permutation (the same for transpositions)", "[-x(u, v, hi), -x(su, sv, inv_pi[lo])]", "[-x(u, v, hi), -x(su, sv, pi[lo])]"),
    ("prof_min", "other", "profiles: pullback size > MINE instead of >= MINE (drops the smallest cases)", "if c < MINE or c > CAP: continue", "if c <= MINE or c > CAP: continue"),
    ("prof_amax", "other", "profiles: independent-set bound AMAX + 1 (extra, harmless cubes)", "if any(sum(p[a] for a in S) > AMAX for S in indep): continue", "if any(sum(p[a] for a in S) > AMAX + 1 for S in indep): continue"),
    ("prof_indep", "other", "profiles: independent sets only up to size M//2 - 1", "for r in range(1, M // 2 + 1)", "for r in range(1, M // 2)"),
    ("prof_refl", "other", "profiles: canonical form only up to rotation (mirror images listed twice)", "for t in (q, q[::-1]):", "for t in (q,):"),
    ("prof_canon", "equiv", "profiles: canonical form by the minimum instead of the maximum", "if best is None or t > best: best = t", "if best is None or t < best: best = t"),
    ("const_L", "under", "configure(): L = M - 4", "M = C = M_; L = M - 2;", "M = C = M_; L = M - 4;"),
    ("const_cap", "under", "configure(): CAP uses (N - M + 3)^2", "CAP = N - 1 + (N - M + 2) ** 2 // 4", "CAP = N - 1 + (N - M + 3) ** 2 // 4"),
    ("const_mine", "over", "configure(): MINE by floor instead of ceiling", "MINE = -(-(N * (N - 1) // 2) // k)", "MINE = (N * (N - 1) // 2) // k"),
    ("const_amax", "other", "configure(): AMAX = 2^k", "AMAX = 2 ** (k - 1)\n\ndef profiles", "AMAX = 2 ** k\n\ndef profiles"),
    ("status", "other", "SAT/UNSAT labels swapped in the runner", 'status = "SAT" if res else ("UNSAT" if res is False else "TIMEOUT")', 'status = "UNSAT" if res else ("SAT" if res is False else "TIMEOUT")'),
]

def run_battery(workdir, stop_at_first=True, only_tests=None, quiet=False):
    results = []
    for (name, argv, marker, tmo) in BATTERY:
        if only_tests and name not in only_tests: continue
        t0 = time.time()
        try:
            r = subprocess.run([PY] + argv, cwd=workdir, capture_output=True, text=True, timeout=tmo)
            out = r.stdout + r.stderr
            ok = (r.returncode == 0 and marker in out)
            why = "" if ok else ("crash/assertion" if r.returncode != 0 else "unexpected output")
            if not ok:
                tail = [l for l in out.strip().split("\n") if l][-3:]
                why += ": " + " | ".join(tail)[:300]
        except subprocess.TimeoutExpired:
            ok = False; why = f"timeout after {tmo} s"
        results.append((name, ok, time.time() - t0, why))
        if not quiet: print(f"      {'pass' if ok else 'FAIL'} {name} ({time.time() - t0:.0f} s){'' if ok else ' ' + why}", flush=True)
        if not ok and stop_at_first: break
    return results

def prepare(workdir, mutated_source=None):
    for f in FILES: shutil.copy(os.path.join(HERE, f), workdir)
    if mutated_source is not None:
        with open(os.path.join(workdir, "oddcycle_c9_cubes.py"), "w") as fh: fh.write(mutated_source)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None); ap.add_argument("--baseline-only", action="store_true"); ap.add_argument("--list", action="store_true")
    ap.add_argument("--full-matrix", action="store_true", help="run the whole battery for every mutant (not only up to the first failing test)")
    a = ap.parse_args()
    if a.list:
        for (mid, kind, desc, old, new) in MUTANTS: print(f"{mid:16s} {kind:6s} {desc}")
        sys.exit(0)
    src = open(os.path.join(HERE, "oddcycle_c9_cubes.py")).read()
    with tempfile.TemporaryDirectory() as td:
        prepare(td)
        print("baseline (unmutated):", flush=True)
        base = run_battery(td, stop_at_first=False)
        if not all(ok for (_, ok, _, _) in base):
            print("BASELINE FAILS: no mutation testing possible"); sys.exit(2)
        print(f"baseline battery passes ({sum(t for (_, _, t, _) in base):.0f} s)", flush=True)
    if a.baseline_only: sys.exit(0)
    summary = []
    for (mid, kind, desc, old, new) in MUTANTS:
        if a.only and mid not in a.only: continue
        n = src.count(old)
        if n != 1:
            print(f"mutant {mid}: the pattern occurs {n} times in the source (harness error)"); summary.append((mid, kind, "ERROR", "")); continue
        print(f"mutant {mid} [{kind}]: {desc}", flush=True)
        with tempfile.TemporaryDirectory() as td:
            prepare(td, src.replace(old, new))
            res = run_battery(td, stop_at_first=not a.full_matrix)
        failed = [name for (name, ok, _, _) in res if not ok]
        verdict = "KILLED by " + ", ".join(failed) if failed else "SURVIVED"
        print(f"  -> {verdict}", flush=True)
        summary.append((mid, kind, verdict, desc))
    print("\n== summary")
    for kind in ("over", "under", "other", "equiv"):
        rows = [r for r in summary if r[1] == kind]
        k = sum(1 for r in rows if r[2].startswith("KILLED"))
        print(f"{kind:6s}: {k} of {len(rows)} killed")
        for (mid, kd, verdict, desc) in rows:
            if not verdict.startswith("KILLED"): print(f"   survived: {mid}: {desc}  [{verdict}]")
    over_surv = [r for r in summary if r[1] == "over" and not r[2].startswith("KILLED")]
    print("DANGEROUS MUTANTS (over-constraining) SURVIVING:", [r[0] for r in over_surv] if over_surv else "none")
