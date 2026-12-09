"""One command for the audit of the L(4) = 7 proof (LEAN_PLAN.md, part D; README item 17): runs the tests, the mutation tests and, with --all, the heavy certificate runs, and prints one line per step.
A step passes if the program exits with 0 and prints the expected marker.  Everything is run from this directory with the Python that runs this script (it needs python-sat) and gcc.

  python run_audit.py            fast set (about 5 minutes on a busy 4-core machine): case list, whole-instance test (quick), symmetry / walk / cardinality tests of the real instance,
                                 audit of the lemma CNF and of the edge-bound CNF, tests of the LRAT tools (quick), mutation tests of the lemma and edge-bound generators, walk clauses of the third encoding and its mutation tests
  python run_audit.py --all      adds: test_lrat.py in full (3 min), whole-instance test in full, mutation tests of the cube generator (about 40 min) and of lrat_check.c (about 20 min),
                                 the whole instance of the third encoding against the oracle, the certificates for the edge counts and the small values (DRUP checked by drup_check, converted and checked as LRAT), one cube solved with the third encoding (cube 20), one cube proof checked both ways (cube 15, about 10 minutes, 0.35 GB of disk)
  python run_audit.py --list     the steps;  --only NAME ...  selected steps;  --summary FILE  also write the table to FILE;  --keep DIR  keep the output of every step in DIR
What it does not do: solve the 21 cubes (python oddcycle_c9_cubes.py --run IDX, 2-9 minutes each; the certificates: cube_proof.py), run the Lean part (not started, see LEAN_PLAN.md)."""
import argparse, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

def py(*args): return [PY] + list(args)

# (name, group, argv, timeout seconds, marker that must occur in the output)
STEPS = [
    ("build the C tools", "fast", ["bash", "-c", "gcc -O2 -Wall -o drup_check drup_check.c && gcc -O2 -Wall -o drup2lrat drup2lrat.c && gcc -O2 -Wall -o lrat_check lrat_check.c && echo BUILT"], 120, "BUILT"),
    ("case list re-derived (21 profiles)", "fast", py("check_profiles.py", "--cli"), 300, "AGREE"),
    ("case list re-derived (7-cycle calibration, 38 profiles)", "fast", py("check_profiles.py", "--cli", "--M", "7"), 300, "AGREE"),
    ("whole cube instance against oracle and second CNF (quick)", "fast", py("test_cube_full.py", "--quick"), 1800, "ALL CONSISTENT"),
    ("symmetry clauses of the real cubes", "fast", py("test_cube_symmetry.py", "20", "6", "0", "3", "--samples", "400"), 1800, "ALL CONSISTENT"),
    ("walk encoding of the real cubes", "fast", py("test_cube_walk.py", "800"), 900, "ALL CONSISTENT"),
    ("cardinality clauses of the real cubes", "fast", py("test_cube_cardinality.py", "300"), 900, "ALL CONSISTENT"),
    ("audit of the lemma CNF", "fast", py("test_lemma_cnf.py"), 900, "ALL CONSISTENT"),
    ("audit of the edge-bound CNF", "fast", py("test_edgebound_cnf.py"), 900, "ALL CONSISTENT"),
    ("LRAT tools: round trips, mutated proofs, soundness (quick)", "fast", py("test_lrat.py", "--quick"), 1800, "ALL CONSISTENT"),
    ("mutation tests of the lemma generator (20 mutants)", "fast", py("mutation_test_lemma.py"), 1800, "DANGEROUS MUTANTS (over-constraining) SURVIVING: none"),
    ("mutation tests of the edge-bound generator (19 mutants)", "fast", py("mutation_test_edgebound.py"), 1800, "DANGEROUS MUTANTS (over-constraining) SURVIVING: none"),
    ("third cube encoding (meet in the middle): walk clauses against the oracle", "fast", py("test_cube_mitm.py", "--walk-only"), 900, "ALL CONSISTENT"),
    ("mutation tests of the third cube encoding (11 mutants)", "fast", py("mutation_test_mitm.py"), 900, "DANGEROUS MUTANTS (over-constraining) SURVIVING: none"),
    # ---- heavy
    ("LRAT tools in full (17 000 mutated proofs)", "all", py("test_lrat.py"), 3600, "ALL CONSISTENT"),
    ("whole cube instance against oracle and second CNF (full)", "all", py("test_cube_full.py"), 7200, "ALL CONSISTENT"),
    ("third cube encoding: whole instance against the oracle and build() (full)", "all", py("test_cube_mitm.py"), 7200, "ALL CONSISTENT"),
    ("mutation tests of the cube generator (47 mutants)", "all", py("mutation_test_cubes.py"), 14400, "DANGEROUS MUTANTS (over-constraining) SURVIVING: none"),
    ("mutation tests of lrat_check.c (17 mutants)", "all", py("mutation_test_lrat_check.py"), 7200, "DANGEROUS MUTANTS (unsound) SURVIVING: none"),
    ("one cube (20) solved with the third encoding", "all", py("cube_mitm.py", "20"), 7200, "UNSAT by the meet-in-the-middle encoding"),
    ("certificates L(j) <= 7, DRUP checked by drup_check", "all", py("small_values_cert.py", "--dir", "@TMP@"), 3600, "\nALL VERIFIED"),
    ("certificates for the edge counts (>= 34 edges), DRUP checked by drup_check", "all", py("edgebound_cert.py", "17", "11", "34", "--dir", "@TMP@"), 3600, "\nALL VERIFIED"),
    ("one cube (15): proof, DRUP check, LRAT conversion and LRAT check", "all",
     ["bash", "-c", "set -e; python=" + PY + "; $python cube_proof.py 15 --dir @TMP@ && ./drup_check @TMP@/cube_15.cnf @TMP@/cube_15.drup && ./drup2lrat @TMP@/cube_15.cnf @TMP@/cube_15.drup | ./lrat_check @TMP@/cube_15.cnf - && echo CUBE15-BOTH-CHECKERS-OK"], 7200, "CUBE15-BOTH-CHECKERS-OK"),
]

def run_step(name, argv, timeout, marker, tmp, keep):
    argv = [a.replace("@TMP@", tmp) for a in argv]
    t0 = time.time()
    try:
        r = subprocess.run(argv, cwd=HERE, capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
        ok = r.returncode == 0 and marker in out
    except subprocess.TimeoutExpired as e:
        out = "TIMEOUT\n" + ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
        ok = False
    dt = time.time() - t0
    if keep:
        with open(os.path.join(keep, name.replace(" ", "_").replace("/", "_")[:80] + ".txt"), "w") as f: f.write(out)
    return ok, dt, out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true"); ap.add_argument("--list", action="store_true"); ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--summary", default=None); ap.add_argument("--keep", default=None)
    a = ap.parse_args()
    steps = [s for s in STEPS if (a.all or s[1] == "fast")]
    if a.only: steps = [s for s in STEPS if any(k.lower() in s[0].lower() for k in a.only)]
    if a.list:
        for (name, group, argv, timeout, marker) in STEPS: print(f"[{group:4s}] {name}")
        sys.exit(0)
    if a.keep: os.makedirs(a.keep, exist_ok=True)
    rows = []; allok = True
    with tempfile.TemporaryDirectory(prefix="audit_run_") as tmp:
        for (name, group, argv, timeout, marker) in steps:
            ok, dt, out = run_step(name, argv, timeout, marker, tmp, a.keep)
            allok &= ok
            last = [l for l in out.strip().split("\n") if l.strip()][-1:] or [""]
            rows.append((name, ok, dt, last[0].strip()[:110]))
            print(f"{'PASS' if ok else 'FAIL'}  {dt:7.0f} s  {name}" + ("" if ok else f"\n      last line: {last[0].strip()[:200]}"), flush=True)
    summary = "\n".join(f"{'PASS' if ok else 'FAIL'}  {dt:7.0f} s  {name}" for (name, ok, dt, last) in rows) + f"\n{'ALL STEPS PASSED' if allok else 'SOME STEPS FAILED'} ({len(rows)} steps)\n"
    print("\n" + summary)
    if a.summary:
        with open(a.summary, "w") as f: f.write(summary)
    sys.exit(0 if allok else 1)
