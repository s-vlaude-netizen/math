"""Certificates for the edge-count facts that the chain of L4_PROOF.md uses (edgebound.py, `build_cnf`): for each shortest-odd-cycle length ell, the CNF 'a graph on n vertices with an induced odd cycle of length ell,
no odd closed walk of length <= g - 2 and at least M edges' is written in DIMACS format, solved with proof logging (CaDiCaL 1.5.3 through pysat) and the DRUP proof is checked by ./drup_check (drup_check.c).
Used for (n, g) = (17, 11) and M = 34 (what the chain needs: the largest class has >= 34 edges, so its odd girth is not >= 11) and M = 33 (the bound 32 quoted from the literature).
usage: python edgebound_cert.py n g M [--dir DIR] [--ells 11 13 ...]   (needs ./drup_check: gcc -O2 -o drup_check drup_check.c)"""
import argparse, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edgebound as eb
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("n", type=int); ap.add_argument("g", type=int); ap.add_argument("M", type=int)
ap.add_argument("--dir", default="."); ap.add_argument("--ells", type=int, nargs="*", default=None); ap.add_argument("--solver", default="cadical153")
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
checker = os.path.join(here, "drup_check")
if not os.path.exists(checker):
    subprocess.run(["gcc", "-O2", "-o", checker, os.path.join(here, "drup_check.c")], check=True)
ells = a.ells or list(range(a.g, a.n + 1, 2))
allok = True
for ell in ells:
    t0 = time.time()
    cl, pid = eb.build_cnf(a.n, a.g, a.M, ell)
    nv = max(abs(l) for c in cl for l in c)
    base = os.path.join(a.dir, f"edge_{a.n}_{a.g}_{a.M}_{ell}")
    with open(base + ".cnf", "w") as f:
        f.write(f"p cnf {nv} {len(cl)}\n")
        for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
    with Solver(name=a.solver, bootstrap_with=cl, with_proof=True) as s:
        res = s.solve()
        t1 = time.time() - t0
        if res:
            print(f"n={a.n} g={a.g} M={a.M} ell={ell}: SAT ({t1:.1f} s): a graph exists, no certificate", flush=True); allok = False; continue
        proof = s.get_proof()
    with open(base + ".drup", "w") as out:
        for line in proof: out.write(line + "\n")
    r = subprocess.run([checker, base + ".cnf", base + ".drup"], capture_output=True, text=True)
    last = [l for l in r.stdout.strip().split("\n") if l][-2:]
    ok = r.returncode == 0 and "s VERIFIED" in r.stdout
    allok &= ok
    print(f"n={a.n} g={a.g} M={a.M} ell={ell}: UNSAT ({nv} variables, {len(cl)} clauses, {len(proof)} proof lines, solve {t1:.1f} s); drup_check: {' | '.join(last)} (total {time.time() - t0:.1f} s)", flush=True)
print("ALL VERIFIED" if allok else "NOT ALL VERIFIED")
sys.exit(0 if allok else 1)
