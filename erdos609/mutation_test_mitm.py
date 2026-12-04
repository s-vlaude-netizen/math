"""Mutation testing of the meet-in-the-middle generator cube_mitm.py (LEAN_PLAN.md, D.9; same method as mutation_test_edgebound.py).

The 21 cubes were also solved with the CNF of cube_mitm.mitm_cnf, whose walk part is new code (A_l(u, v) = "a walk of length l from u to v exists", closed walks of length L = M - 2 forbidden by "A_a(u, v) and A_b(v, u)").
A fault of the walk part that removes solutions of the specification could turn a satisfiable cube into a false UNSAT, so the oracle test of the walk clauses (`test_cube_mitm.py --walk-only`: the colour classes 1..3 fixed as
assumptions to random graphs, accepted exactly if all have odd girth >= M, for M = 5, 7, 9, 11) has to notice every such fault.
One small change is made to the source of cube_mitm.py in a temporary copy and the test is run against the mutated source.  KILLED = the test fails (a wrong verdict or a crash), SURVIVED = it passes.
Classes: over = removes graphs that satisfy the specification (the dangerous kind: a false UNSAT), under = admits graphs that violate it (a false SAT), same = exactly the same solutions (survival is expected: a kill would mean that the test
is sensitive to the encoding and not to the specification).
usage: python mutation_test_mitm.py [--only ID ...] [--list]"""
import os, sys, shutil, subprocess, tempfile, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["cube_mitm.py", "cube_spec.py", "test_cube_mitm.py"]
PY = sys.executable
TARGET = "cube_mitm.py"

# (id, kind, description, old text, new text); `old` must occur exactly once in the source
MUTANTS = [
    ("split_unbalanced", "same", "A_l built from A_(l-1) and A_1 (layer by layer, as in build()) instead of two halves: another derivation of the same walk variables", "a, b = l // 2, l - l // 2", "a, b = l - 1, 1"),
    ("forbid_same_direction", "same", "forbid A_a(u, v) and A_b(u, v) (a walk of length a and one of length b between the same ends: also a closed walk of length L) instead of A_b(v, u)", "cl.append([-Aa[(u, v)], -Ab[(v, u)]])", "cl.append([-Aa[(u, v)], -Ab[(u, v)]])"),
    ("colour0_too", "same", "closed walks forbidden in colour 0 as well (redundant for the cubes: colour 0 lies in a pullback of C_M; the test does not constrain colour 0)", "    for c in range(1, k):\n        A = {1:", "    for c in range(0, k):\n        A = {1:"),
    ("length_short", "under", "closed walks forbidden only up to length L - 2 (at least 3)", "a, b = L // 2, L - L // 2\n        Aa, Ab = get(a), get(b)\n        for u", "a, b = max(L - 2, 3) // 2, max(L - 2, 3) - max(L - 2, 3) // 2\n        Aa, Ab = get(a), get(b)\n        for u"),
    ("colours_short", "under", "the last colour has no walk clauses", "    for c in range(1, k):\n        A = {1:", "    for c in range(1, k - 1):\n        A = {1:"),
    ("compose_wrong", "under", "a derived walk variable is set for (u, u) instead of (u, v)", "cl.append([-Aa[(u, w)], -Ab[(w, v)], cur[(u, v)]])", "cl.append([-Aa[(u, w)], -Ab[(w, v)], cur[(u, u)]])"),
    ("only_diagonal", "under", "only the closed walks that return to the start after a steps are forbidden (u = v)", "if (u, v) in Aa and (v, u) in Ab:\n                    cl.append", "if u == v and (u, v) in Aa and (v, u) in Ab:\n                    cl.append"),
    ("compose_one_side", "under", "A_l(u, v) derived from A_a(u, w) alone (no step into v checked)", "cl.append([-Aa[(u, w)], -Ab[(w, v)], cur[(u, v)]])", "cl.append([-Aa[(u, w)], cur[(u, v)]])"),
    ("length_long", "over", "closed walks forbidden up to length L + 2 (includes the cycles of length M)", "a, b = L // 2, L - L // 2\n        Aa, Ab = get(a), get(b)\n        for u", "a, b = (L + 2) // 2, (L + 2) - (L + 2) // 2\n        Aa, Ab = get(a), get(b)\n        for u"),
    ("aux_collision", "over", "the derived walk variables of one length are all the same variable", "top += 1; cur[(u, v)] = top", "cur[(u, v)] = top + 1"),
    ("split_even", "over", "closed walks of even length L - 1 forbidden (a = b)", "a, b = L // 2, L - L // 2\n        Aa, Ab = get(a), get(b)\n        for u", "a, b = L // 2, L // 2\n        Aa, Ab = get(a), get(b)\n        for u"),
]

def prepare(workdir, mutated_source=None):
    for f in FILES: shutil.copy(os.path.join(HERE, f), workdir)
    if mutated_source is not None:
        with open(os.path.join(workdir, TARGET), "w") as fh: fh.write(mutated_source)

def run_test(workdir):
    t0 = time.time()
    try:
        r = subprocess.run([PY, "test_cube_mitm.py", "--walk-only", "--quick"], cwd=workdir, capture_output=True, text=True, timeout=900)
        out = r.stdout + r.stderr
        ok = r.returncode == 0 and "ALL CONSISTENT" in out
        keep = [l.strip() for l in out.strip().split("\n") if l.strip() and ("MISMATCH" in l or "Traceback" in l or "Error" in l or "PROBLEMS" in l)]
        why = "" if ok else (" | ".join(keep[:3]) if keep else " | ".join([l for l in out.strip().split("\n") if l][-3:]))[:300]
    except subprocess.TimeoutExpired:
        ok = False; why = "timeout"
    return ok, time.time() - t0, why

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for (mid, kind, desc, old, new) in MUTANTS: print(f"{mid:22s} {kind:6s} {desc}")
        sys.exit(0)
    src = open(os.path.join(HERE, TARGET)).read()
    with tempfile.TemporaryDirectory() as td:
        prepare(td)
        ok, t, why = run_test(td)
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
            ok, t, why = run_test(td)
        verdict = "SURVIVED" if ok else "KILLED"
        print(f"mutant {mid} [{kind}]: {desc}\n  -> {verdict} ({t:.0f} s){'' if ok else ': ' + why[:200]}", flush=True)
        summary.append((mid, kind, verdict, desc))
    print("\n== summary")
    for kind in ("over", "under", "same"):
        rows = [r for r in summary if r[1] == kind]
        print(f"{kind:6s}: {sum(1 for r in rows if r[2] == 'KILLED')} of {len(rows)} killed")
        for (mid, kd, verdict, desc) in rows:
            if (verdict != "KILLED") != (kind == "same"): print(f"   {'survived' if verdict != 'KILLED' else 'killed'}: {mid}: {desc}  [{verdict}]")
    over_surv = [r for r in summary if r[1] == "over" and r[2] != "KILLED"]
    errs = [r for r in summary if r[2] == "ERROR"]
    print("DANGEROUS MUTANTS (over-constraining) SURVIVING:", [r[0] for r in over_surv] if over_surv else "none")
    if errs: print("HARNESS ERRORS:", [r[0] for r in errs])
