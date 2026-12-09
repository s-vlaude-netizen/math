"""Mutation testing of the edge-bound generator edgebound.py (LEAN_PLAN.md, D.7; same method as mutation_test_cubes.py and mutation_test_lemma.py).

The four certificates of step 3a of L4_PROOF.md ("no non-bipartite graph on 17 vertices with odd girth >= 11 has >= 34 edges", `edgebound_cert.py 17 11 34`) are UNSAT answers for the CNFs of
`edgebound.build_cnf(17, 11, 34, ell)`, ell = 11, 13, 15, 17.  A fault of the generator that removes solutions of the specification could turn a satisfiable instance into a false UNSAT, so the
battery `test_edgebound_cnf.py` (oracle by direct computation against the clauses, with the edge variables as assumptions) has to notice every such fault.
One small change is made to the source of edgebound.py in a temporary copy of the scripts and the battery is run against the mutated source.  A mutant is KILLED if the battery fails, it SURVIVES if it passes.
Classes: over = removes graphs that satisfy the specification (the dangerous kind: a false UNSAT), under = admits graphs that violate the specification (a false SAT; the certificate could then not be produced),
same = exactly the same set of solutions as the original (survival is expected: a kill would mean that a test is sensitive to the encoding and not to the specification), other = changes the instance.
usage: python mutation_test_edgebound.py [--only ID ...] [--list] [--tests quick|full]"""
import os, sys, shutil, subprocess, tempfile, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["edgebound.py", "cube_spec.py", "test_edgebound_cnf.py"]
PY = sys.executable
TARGET = "edgebound.py"

# (id, kind, description, old text, new text); `old` must occur exactly once in the source
MUTANTS = [
    ("edge_to_walk", "under", "an edge no longer starts a walk of length 1 (the walk variables of length 1 are free)", "if u != v: w[(1, u, v)] = e(u, v)", "if u != v: top += 1; w[(1, u, v)] = top"),
    ("walk_len", "under", "walk propagation one step short", "for l in range(1, maxl):", "for l in range(1, maxl - 1):"),
    ("walk_noreturn", "under", "a walk may not return to its start (closed walks are never derived)", "                    if t == v: continue", "                    if t == v or t == u: continue"),
    ("walk_directed", "under", "after the first step a walk only moves to higher vertex numbers (directed walks)", "                    if t == v: continue", "                    if t == v or t < v: continue"),
    ("closed_short", "under", "closed odd walks forbidden only up to length maxl - 2", "for l in range(3, maxl + 1, 2):", "for l in range(3, maxl, 2):"),
    ("closed_no3", "same", "triangles (closed walks of length 3) not forbidden (a closed walk of length 3 gives one of length 5, by stepping back and forth along an edge, and that stays forbidden)", "for l in range(3, maxl + 1, 2):", "for l in range(5, maxl + 1, 2):"),
    ("maxl_minus", "under", "odd girth >= g - 2 instead of >= g (closed odd walks only up to g - 4)", "maxl = g - 2", "maxl = g - 4"),
    ("chords_free", "under", "chords of the odd cycle are no longer forbidden (the cycle need not be induced; a chord is excluded anyway if ell = g, so this is visible only for ell > g)", "clauses.append([e(i, j)] if adjacent else [-e(i, j)])", "if adjacent: clauses.append([e(i, j)])"),
    ("cycle_edges_free", "under", "the edges of the odd cycle are no longer forced", "clauses.append([e(i, j)] if adjacent else [-e(i, j)])", "if not adjacent: clauses.append([-e(i, j)])"),
    ("m_down", "under", "at least M - 1 edges", "bound=M,", "bound=M - 1,"),
    ("maxl_plus", "over", "odd girth >= g + 2 instead of >= g (closed odd walks up to g are forbidden, which includes the cycle of length g)", "maxl = g - 2", "maxl = g"),
    ("m_up", "over", "at least M + 1 edges", "bound=M,", "bound=M + 1,"),
    ("cycle_not_counted", "over", "the edges inside the cycle are not counted (M edges outside the cycle are required)", "lits = list(pid.values())", "lits = [x for (p, x) in pid.items() if not (p[0] < ell and p[1] < ell)]"),
    ("cycle_wrap", "other", "the closing edge of the cycle is (0, ell - 2) instead of (0, ell - 1)", "adjacent = (j == i + 1) or (i == 0 and j == ell - 1)", "adjacent = (j == i + 1) or (i == 0 and j == ell - 2)"),
    ("cycle_step", "other", "cycle edges (i, i + 2) instead of (i, i + 1)", "adjacent = (j == i + 1) or (i == 0 and j == ell - 1)", "adjacent = (j == i + 2) or (i == 0 and j == ell - 1)"),
    ("card_atmost", "other", "at most M edges instead of at least", "CardEnc.atleast(lits=lits", "CardEnc.atmost(lits=lits"),
    ("top_collision", "other", "the auxiliary variables of the cardinality encoder collide with the walk variables", "top_id=top,", "top_id=cnt,"),
    ("closed_last_vertex", "same", "closed odd walks are not forbidden at the last vertex (the other vertices of the walk are forbidden anyway)", "        for u in range(n):\n            clauses.append([-w[(l, u, u)]])", "        for u in range(n - 1):\n            clauses.append([-w[(l, u, u)]])"),
    ("totalizer", "same", "totalizer instead of sequential-counter cardinality (another CNF for the same condition)", "encoding=EncType.seqcounter", "encoding=EncType.totalizer"),
]

def prepare(workdir, mutated_source=None):
    for f in FILES: shutil.copy(os.path.join(HERE, f), workdir)
    if mutated_source is not None:
        with open(os.path.join(workdir, TARGET), "w") as fh: fh.write(mutated_source)

def run_test(workdir, tests):
    argv = ["test_edgebound_cnf.py"] + (["--quick"] if tests == "quick" else [])
    t0 = time.time()
    try:
        r = subprocess.run([PY] + argv, cwd=workdir, capture_output=True, text=True, timeout=900)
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
        for (mid, kind, desc, old, new) in MUTANTS: print(f"{mid:18s} {kind:6s} {desc}")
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
    for kind in ("over", "under", "other", "same"):
        rows = [r for r in summary if r[1] == kind]
        print(f"{kind:6s}: {sum(1 for r in rows if r[2] == 'KILLED')} of {len(rows)} killed")
        for (mid, kd, verdict, desc) in rows:
            if (verdict != "KILLED") != (kind == "same"): print(f"   {'survived' if verdict != 'KILLED' else 'killed'}: {mid}: {desc}  [{verdict}]")
    over_surv = [r for r in summary if r[1] == "over" and r[2] != "KILLED"]
    print("DANGEROUS MUTANTS (over-constraining) SURVIVING:", [r[0] for r in over_surv] if over_surv else "none")
