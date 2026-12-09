"""Mutation testing of the lemma generator lemma_hom_cegar.py (LEAN_PLAN.md, D.1, second part; same method as mutation_test_cubes.py).

One small change is made to the source of lemma_hom_cegar.py in a temporary copy of the scripts, and test_lemma_cnf.py (with --skip-shipped: the shipped final CNF is not compared with the generated clauses,
so only the oracle comparisons can notice the change) is run against the mutated source.  A mutant is KILLED if the test fails, it SURVIVES if the test passes.
Classes: over = removes valid solutions of the specification (could turn a counterexample of the lemma into a false UNSAT: the dangerous kind), under = admits graphs that violate the specification,
equiv = sound but different (the same set of solutions up to the symmetry that the clauses break; the exact-definition test of the symmetry clauses is expected to notice these), other = changes the instance,
same = has exactly the same set of solutions as the original (survival is expected, a kill would mean that a test is sensitive to the encoding and not to the specification).
usage: python mutation_test_lemma.py [--only ID ...] [--list] [--tests quick|full]"""
import os, sys, shutil, subprocess, tempfile, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["lemma_hom_cegar.py", "cube_spec.py", "test_lemma_cnf.py"]
PY = sys.executable
TARGET = "lemma_hom_cegar.py"

# (id, kind, description, old text, new text); `old` must occur exactly once in the source
MUTANTS = [
    ("edge_to_walk", "under", "an edge no longer starts a walk of length 1", "for (u, v) in eid: cl.append([-e(u, v), w(1, u, v)])", "for (u, v) in eid: pass"),
    ("walk_len", "under", "walk propagation one step short", "for l in range(1, L):", "for l in range(1, L - 1):"),
    ("walk_step_2", "over", "a step of a walk adds 2 to the length (every edge u-v-u closes a walk of length 3)", "cl.append([-w(l, u, v), -e(v, t), w(l + 1, u, t)])", "cl.append([-w(l, u, v), -e(v, t), w(l + 2, u, t)])"),
    ("walk_noreturn", "under", "a walk may not return to its start (closed walks are never derived)", "                if t == v: continue", "                if t == v or t == u: continue"),
    ("closed_short", "under", "closed odd walks forbidden only up to length L - 2", "for l in range(3, L + 1, 2):", "for l in range(3, L, 2):"),
    ("closed_no3", "same", "triangles (closed walks of length 3) not forbidden (a closed walk of length 3 gives one of length 5, by stepping back and forth along an edge, and that stays forbidden)", "for l in range(3, L + 1, 2):", "for l in range(5, L + 1, 2):"),
    ("chords_free", "same", "chords of the 9-cycle are no longer forbidden (each chord closes an odd cycle of length 3, 5 or 7, which stays forbidden)", "cl.append([e(i, j)] if (j == i + 1 or (i == 0 and j == C - 1)) else [-e(i, j)])", "if (j == i + 1 or (i == 0 and j == C - 1)): cl.append([e(i, j)])"),
    ("cycle_wrap", "other", "the closing edge of the cycle is (0, C - 2) instead of (0, C - 1)", "(i == 0 and j == C - 1)) else [-e(i, j)])", "(i == 0 and j == C - 2)) else [-e(i, j)])"),
    ("cycle_step", "other", "cycle edges (i, i + 2) instead of (i, i + 1)", "cl.append([e(i, j)] if (j == i + 1 or", "cl.append([e(i, j)] if (j == i + 2 or"),
    ("min_up", "over", "at least min + 1 edges", "bound=a.min,", "bound=a.min + 1,"),
    ("min_down", "under", "at least min - 1 edges", "bound=a.min,", "bound=a.min - 1,"),
    ("card_atmost", "other", "at most min edges instead of at least", "CardEnc.atleast(lits=list(eid.values())", "CardEnc.atmost(lits=list(eid.values())"),
    ("sym_chain", "over", "lex-leader chain broken (every cell compared on its own)", "cl.append(([-prev] if prev else []) + [-e(u, v), e(su, sv)])", "cl.append([-e(u, v), e(su, sv)])"),
    ("sym_equal", "under", "the equality literal is not forced when both edges are present", "        cl.append(([-prev] if prev else []) + [e(u, v), e(su, sv), q])\n", "        pass\n"),
    ("sym_swap_cycle", "over", "swaps of a cycle vertex with outside vertices as generators", "for i, j in itertools.combinations(range(C, N), 2):", "for i, j in itertools.combinations(range(C - 1, N), 2):"),
    ("sym_rot_drop", "under", "rotation of the cycle no longer a generator", "    lex_leader(rot)", "    pass"),
    ("sym_refl_drop", "under", "reflection of the cycle no longer a generator", "    lex_leader(refl)", "    pass"),
    ("sym_rot2", "equiv", "rotation by 2 instead of 1 (sound; the specified generator is rotation by 1)", "for i in range(C): rot[i] = (i + 1) % C", "for i in range(C): rot[i] = (i + 2) % C"),
    ("sym_refl2", "equiv", "reflection about another axis (sound; the specified generator is i -> -i)", "for i in range(C): refl[i] = (-i) % C", "for i in range(C): refl[i] = (1 - i) % C"),
    ("sym_order", "equiv", "lex-max instead of lex-min leader (sound; the specified order is lex-min)", "cl.append(([-prev] if prev else []) + [-e(u, v), e(su, sv)])", "cl.append(([-prev] if prev else []) + [e(u, v), -e(su, sv)])"),
]

def prepare(workdir, mutated_source=None):
    for f in FILES: shutil.copy(os.path.join(HERE, f), workdir)
    os.makedirs(os.path.join(workdir, "results"), exist_ok=True)
    shutil.copy(os.path.join(HERE, "results", "lemma_hom_cegar_final.cnf.gz"), os.path.join(workdir, "results"))
    if mutated_source is not None:
        with open(os.path.join(workdir, TARGET), "w") as fh: fh.write(mutated_source)

def run_test(workdir, tests):
    argv = ["test_lemma_cnf.py", "--skip-shipped"] + (["--quick"] if tests == "quick" else [])
    t0 = time.time()
    try:
        r = subprocess.run([PY] + argv, cwd=workdir, capture_output=True, text=True, timeout=600)
        out = r.stdout + r.stderr
        ok = r.returncode == 0 and "ALL CONSISTENT" in out
        keep = [l.strip() for l in out.strip().split("\n") if l.strip() and ("mismatches" in l and "mismatches 0" not in l or "Traceback" in l or "Error" in l or "PROBLEMS" in l)]
        why = "" if ok else (" | ".join(keep) if keep else " | ".join([l for l in out.strip().split("\n") if l][-3:]))[:300]
    except subprocess.TimeoutExpired:
        ok = False; why = "timeout"
    return ok, time.time() - t0, why

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None); ap.add_argument("--list", action="store_true"); ap.add_argument("--tests", default="full", choices=["quick", "full"])
    a = ap.parse_args()
    if a.list:
        for (mid, kind, desc, old, new) in MUTANTS: print(f"{mid:16s} {kind:6s} {desc}")
        sys.exit(0)
    src = open(os.path.join(HERE, TARGET)).read()
    with tempfile.TemporaryDirectory() as td:
        prepare(td)
        ok, t, why = run_test(td, a.tests)
        print(f"baseline (unmutated): {'passes' if ok else 'FAILS ' + why} ({t:.0f} s)", flush=True)
        if not ok: sys.exit(2)
    summary = []
    for (mid, kind, desc, old, new) in MUTANTS:
        if a.only and mid not in a.only: continue
        n = src.count(old)
        if n != 1:
            print(f"mutant {mid}: the pattern occurs {n} times in the source (harness error)"); summary.append((mid, kind, "ERROR", desc)); continue
        with tempfile.TemporaryDirectory() as td:
            prepare(td, src.replace(old, new))
            ok, t, why = run_test(td, a.tests)
        verdict = "SURVIVED" if ok else "KILLED"
        print(f"mutant {mid} [{kind}]: {desc}\n  -> {verdict} ({t:.0f} s){'' if ok else ': ' + why[:200]}", flush=True)
        summary.append((mid, kind, verdict, desc))
    print("\n== summary")
    for kind in ("over", "under", "other", "equiv", "same"):
        rows = [r for r in summary if r[1] == kind]
        print(f"{kind:6s}: {sum(1 for r in rows if r[2] == 'KILLED')} of {len(rows)} killed")
        for (mid, kd, verdict, desc) in rows:
            if (verdict != "KILLED") != (kind == "same"): print(f"   {'survived' if verdict != 'KILLED' else 'killed'}: {mid}: {desc}  [{verdict}]")
    over_surv = [r for r in summary if r[1] == "over" and r[2] != "KILLED"]
    print("DANGEROUS MUTANTS (over-constraining) SURVIVING:", [r[0] for r in over_surv] if over_surv else "none")
