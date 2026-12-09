"""Certificate for one cube of oddcycle_c9_cubes.py (the real instance k = 4, N = 17, L = 7, 21 cubes): write the CNF in DIMACS format, solve it with proof logging,
write the DRUP/DRAT proof; then check it with  ./drup_check cube_IDX.cnf cube_IDX.drup  (drup_check.c, gcc -O2 -o drup_check drup_check.c).
usage: python cube_proof.py IDX [--dir DIR] [--solver cadical153]"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oddcycle_c9_cubes as cc
from pysat.solvers import Solver

ap = argparse.ArgumentParser()
ap.add_argument("idx", type=int); ap.add_argument("--dir", default="."); ap.add_argument("--solver", default="cadical153")
a = ap.parse_args()
P = cc.profiles()
profile = P[a.idx]
t0 = time.time()
cl, x, eid, lab = cc.build(profile)
nvars = max(abs(l) for c in cl for l in c)
base = os.path.join(a.dir, f"cube_{a.idx}")
with open(base + ".cnf", "w") as f:
    f.write(f"p cnf {nvars} {len(cl)}\n")
    for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
print(f"cube {a.idx} profile {profile}: {nvars} variables, {len(cl)} clauses written to {base}.cnf ({time.time() - t0:.1f} s)", flush=True)
with Solver(name=a.solver, bootstrap_with=cl, with_proof=True) as s:
    res = s.solve()
    print(f"cube {a.idx}: {'SAT' if res else 'UNSAT'} with {a.solver} ({time.time() - t0:.1f} s)", flush=True)
    if res is False:
        proof = s.get_proof()
        with open(base + ".drup", "w") as out:
            for line in proof: out.write(line + "\n")
        print(f"cube {a.idx}: proof of {len(proof)} lines written to {base}.drup ({time.time() - t0:.1f} s)", flush=True)
