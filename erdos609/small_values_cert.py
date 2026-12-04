"""Certificates for step 1 of L4_PROOF.md (L(j) <= 7 for j = 1, 2, 3, as used by the pigeonhole lemma): for k = 1, 2, 3 and N = 2^k + 1 the CNF 'a k-colouring of K_N in which no colour class contains an odd cycle of length <= 7'
is written with NO auxiliary variables: one colour per pair, and for every colour and every cycle of length 3, 5, 7 (as far as N allows) the clause 'not all edges of this cycle have this colour'.  The CNF is solved with proof logging
(CaDiCaL 1.5.3 through pysat) and the DRUP proof is checked by ./drup_check; UNSAT then means that every k-colouring of K_{2^k+1} has a monochromatic odd cycle of length <= 7.  (The exact values L(1) = 3, L(2) = 5, L(3) = 5 need the smaller bound L
instead of 7; --L 5 gives the instances for 'no monochromatic odd cycle of length <= 5'.)
usage: python small_values_cert.py [--L 7] [--dir DIR]   (needs ./drup_check: gcc -O2 -o drup_check drup_check.c)"""
import argparse, itertools, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cube_spec as sp
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("--L", type=int, default=7); ap.add_argument("--dir", default="."); ap.add_argument("--ks", type=int, nargs="*", default=[1, 2, 3])
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
checker = os.path.join(here, "drup_check")
if not os.path.exists(checker): subprocess.run(["gcc", "-O2", "-o", checker, os.path.join(here, "drup_check.c")], check=True)
allok = True
for k in a.ks:
    N = 2 ** k + 1
    pid = {e: i for i, e in enumerate(itertools.combinations(range(N), 2))}
    def var(u, v, c):
        if u > v: u, v = v, u
        return 1 + pid[(u, v)] * k + c
    cl = []
    for e in pid:
        cl.append([var(*e, c) for c in range(k)])
        for c1, c2 in itertools.combinations(range(k), 2): cl.append([-var(*e, c1), -var(*e, c2)])
    ncyc = 0
    for ell in range(3, min(a.L, N) + 1, 2):
        for cyc in sp.odd_cycles(N, ell):
            ncyc += 1
            for c in range(k): cl.append([-var(cyc[t], cyc[(t + 1) % ell], c) for t in range(ell)])
    nv = k * len(pid)
    base = os.path.join(a.dir, f"small_k{k}_L{a.L}")
    with open(base + ".cnf", "w") as f:
        f.write(f"p cnf {nv} {len(cl)}\n")
        for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    with Solver(name="cadical153", bootstrap_with=cl, with_proof=True) as s:
        res = s.solve()
        if res:
            print(f"k = {k}, N = {N}: SAT: a colouring without monochromatic odd cycles of length <= {a.L} exists"); allok = False; continue
        proof = s.get_proof()
    with open(base + ".drup", "w") as out:
        for line in proof: out.write(line + "\n")
    r = subprocess.run([checker, base + ".cnf", base + ".drup"], capture_output=True, text=True)
    ok = r.returncode == 0 and "s VERIFIED" in r.stdout
    allok &= ok
    print(f"k = {k}, N = {N}: {ncyc} odd cycles of length <= {a.L}, {nv} variables, {len(cl)} clauses: UNSAT, proof of {len(proof)} lines; drup_check: {'s VERIFIED' if ok else 'NOT VERIFIED'} ({time.time() - t0:.1f} s)", flush=True)
print("ALL VERIFIED" if allok else "NOT ALL VERIFIED")
sys.exit(0 if allok else 1)
